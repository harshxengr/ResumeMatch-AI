import asyncio

from groq import APIError, AsyncGroq
from pydantic import ValidationError

from .document_reader import read_uploaded_document
from .llm import get_job_description, get_resume
from .models import AnalysisError, BatchResult, MatchResult
from .scoring import calculate_match

MAX_FILES = 5
MAX_JOB_LENGTH = 20_000
MAX_CONCURRENT_REQUESTS = 3


async def analyze_resumes(
    client: AsyncGroq,
    job_text: str,
    documents: list[tuple[str, bytes]],
    semaphore: asyncio.Semaphore,
) -> BatchResult:

    job_text = job_text.strip()

    if not job_text:
        raise ValueError("Job description cannot be empty.")

    if len(job_text) > MAX_JOB_LENGTH:
        raise ValueError("Job description is too long.")

    if not 1 <= len(documents) <= MAX_FILES:
        raise ValueError(f"Upload between 1 and {MAX_FILES} resumes.")

    # Extract the job description only once.
    async with semaphore:
        job = await get_job_description(client, job_text)

    async def process_resume(
        filename: str,
        content: bytes,
    ) -> MatchResult | AnalysisError:

        try:
            async with semaphore:
                # Document parsing is synchronous.
                # Move it off the event loop.
                resume_text = await asyncio.to_thread(
                    read_uploaded_document,
                    filename,
                    content,
                )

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

        except (APIError, ValidationError, RuntimeError):
            return AnalysisError(
                filename=filename,
                message="AI extraction failed. Please try again.",
            )

        except ValueError as exc:
            return AnalysisError(
                filename=filename,
                message=str(exc),
            )

    outcomes = await asyncio.gather(
        *(process_resume(filename, content) for filename, content in documents)
    )

    results = [item for item in outcomes if isinstance(item, MatchResult)]

    errors = [item for item in outcomes if isinstance(item, AnalysisError)]

    results.sort(
        key=lambda result: (
            result.score is not None,
            result.score or 0,
        ),
        reverse=True,
    )

    return BatchResult(
        job=job,
        results=results,
        errors=errors,
    )
