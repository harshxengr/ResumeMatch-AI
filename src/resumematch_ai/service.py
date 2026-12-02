import asyncio
import logging
from time import perf_counter

from groq import APIError, AsyncGroq
from pydantic import ValidationError

from .config import (
    MAX_FILES,
    MAX_JOB_LENGTH,
)
from .document_reader import read_uploaded_document
from .llm import get_job_description, get_resume
from .matching import validate_job
from .models import AnalysisError, BatchResult, MatchResult
from .scoring import calculate_match

logger = logging.getLogger(__name__)


def validate_request(
    job_text: str,
    documents: list[tuple[str, bytes]],
) -> None:
    if not job_text.strip():
        raise ValueError("Job description cannot be empty.")

    if len(job_text) > MAX_JOB_LENGTH:
        raise ValueError("Job description is too long.")

    if not 1 <= len(documents) <= MAX_FILES:
        raise ValueError(f"Upload between 1 and {MAX_FILES} resumes.")


async def parse_document(
    filename: str,
    content: bytes,
    semaphore: asyncio.Semaphore,
) -> tuple[str, str] | AnalysisError:
    try:
        async with semaphore:
            text = await asyncio.to_thread(
                read_uploaded_document,
                filename,
                content,
            )

        return filename, text

    except ValueError as exc:
        return AnalysisError(
            filename=filename,
            message=str(exc),
        )


async def analyze_resumes(
    client: AsyncGroq,
    job_text: str,
    documents: list[tuple[str, bytes]],
    semaphore: asyncio.Semaphore,
) -> BatchResult:
    started_at = perf_counter()
    job_text = job_text.strip()

    validate_request(job_text, documents)

    logger.info(
        "event=analysis_started documents=%d",
        len(documents),
    )

    parsed_documents = await asyncio.gather(
        *(
            parse_document(filename, content, semaphore)
            for filename, content in documents
        )
    )

    valid_documents = [item for item in parsed_documents if isinstance(item, tuple)]

    errors = [item for item in parsed_documents if isinstance(item, AnalysisError)]

    if not valid_documents:
        logger.info("event=analysis_rejected reason=no_valid_documents")

        raise ValueError(f"No readable resumes. {errors[0].message}")

    async with semaphore:
        job = await get_job_description(client, job_text)

    validate_job(job, job_text)

    async def process_resume(
        filename: str,
        resume_text: str,
    ) -> MatchResult | AnalysisError:
        try:
            async with semaphore:
                resume = await get_resume(
                    client,
                    resume_text,
                )

            return calculate_match(
                filename=filename,
                job=job,
                resume=resume,
                resume_text=resume_text,
            )

        except (APIError, ValidationError, RuntimeError) as exc:
            logger.warning(
                "event=resume_analysis_failed error_type=%s",
                type(exc).__name__,
            )

            return AnalysisError(
                filename=filename,
                message="AI extraction failed. Please try again.",
            )

    outcomes = await asyncio.gather(
        *(process_resume(filename, text) for filename, text in valid_documents)
    )

    results = [item for item in outcomes if isinstance(item, MatchResult)]

    errors.extend(item for item in outcomes if isinstance(item, AnalysisError))

    results.sort(
        key=lambda result: (
            result.score is not None,
            result.score or 0,
        ),
        reverse=True,
    )

    logger.info(
        "event=analysis_completed successful=%d failed=%d latency_ms=%.2f",
        len(results),
        len(errors),
        (perf_counter() - started_at) * 1000,
    )

    return BatchResult(
        job=job,
        results=results,
        errors=errors,
    )
