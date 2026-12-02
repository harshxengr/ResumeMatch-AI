import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import FileResponse
from groq import APIError, AsyncGroq
from pydantic import ValidationError

from .config import (
    ANALYSIS_TIMEOUT,
    GROQ_MAX_RETRIES,
    GROQ_TIMEOUT,
    MAX_CONCURRENT_REQUESTS,
    MAX_FILE_SIZE,
    MAX_FILES,
    configure_logging,
    get_api_key,
)
from .models import BatchResult
from .service import analyze_resumes

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = get_api_key()
    configure_logging()

    async with AsyncGroq(
        api_key=api_key,
        timeout=GROQ_TIMEOUT,
        max_retries=GROQ_MAX_RETRIES,
    ) as client:
        app.state.groq = client

        app.state.semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

        logger.info("event=application_started")

        yield

        logger.info("event=application_stopped")


app = FastAPI(
    title="ResumeMatch AI",
    description="Explainable AI-powered resume analysis",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(
        Path(__file__).with_name("index.html"),
        media_type="text/html",
    )


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post(
    "/api/v1/analyze",
    response_model=BatchResult,
)
async def analyze(
    request: Request,
    job_description: Annotated[str, Form()],
    files: Annotated[list[UploadFile], File()],
):
    try:
        if not 1 <= len(files) <= MAX_FILES:
            raise HTTPException(
                status_code=400,
                detail=f"Upload between 1 and {MAX_FILES} resumes.",
            )

        async with asyncio.timeout(ANALYSIS_TIMEOUT):
            documents = []

            for file in files:
                content = await file.read(MAX_FILE_SIZE + 1)

                documents.append(
                    (
                        Path(file.filename or "resume").name,
                        content,
                    )
                )

            return await analyze_resumes(
                client=request.app.state.groq,
                job_text=job_description,
                documents=documents,
                semaphore=request.app.state.semaphore,
            )

    except TimeoutError as exc:
        logger.warning("event=analysis_timeout")

        raise HTTPException(
            status_code=504,
            detail="Analysis timed out. Please try again.",
        ) from exc

    except (APIError, ValidationError, RuntimeError) as exc:
        logger.warning(
            "event=analysis_failed error_type=%s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail="AI processing failed. Please try again.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    finally:
        for file in files:
            await file.close()
