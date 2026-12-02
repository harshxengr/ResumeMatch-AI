import argparse
import asyncio
import sys
from pathlib import Path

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
from .document_reader import read_text, supported_resume_files
from .service import analyze_resumes


async def run(args: argparse.Namespace) -> int:
    job_text = read_text(args.job_description)
    files = supported_resume_files(args.resume_folder)

    if not 1 <= len(files) <= MAX_FILES:
        print(
            f"Provide between 1 and {MAX_FILES} resumes.",
            file=sys.stderr,
        )
        return 1

    documents = []

    for file in files:
        with file.open("rb") as stream:
            documents.append((file.name, stream.read(MAX_FILE_SIZE + 1)))

    api_key = get_api_key()
    configure_logging()

    async with AsyncGroq(
        api_key=api_key,
        timeout=GROQ_TIMEOUT,
        max_retries=GROQ_MAX_RETRIES,
    ) as client:
        async with asyncio.timeout(ANALYSIS_TIMEOUT):
            result = await analyze_resumes(
                client=client,
                job_text=job_text,
                documents=documents,
                semaphore=asyncio.Semaphore(MAX_CONCURRENT_REQUESTS),
            )

    print(result.model_dump_json(indent=2))

    return 0 if result.results else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI-powered resume analysis",
    )

    parser.add_argument(
        "--job-description",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--resume-folder",
        type=Path,
        default=Path("examples/resumes"),
    )

    args = parser.parse_args()

    try:
        return asyncio.run(run(args))

    except TimeoutError:
        print("Analysis timed out.", file=sys.stderr)
        return 1

    except (APIError, ValidationError, RuntimeError):
        print("Analysis failed.", file=sys.stderr)
        return 1

    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
