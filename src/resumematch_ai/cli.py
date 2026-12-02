import argparse
import asyncio
import sys
from pathlib import Path

from groq import APIError, AsyncGroq
from pydantic import ValidationError

from .config import get_api_key
from .document_reader import (
    MAX_FILE_SIZE,
    read_text,
    supported_resume_files,
)
from .service import (
    MAX_CONCURRENT_REQUESTS,
    MAX_FILES,
    analyze_resumes,
)


async def run(args) -> int:

    job_text = read_text(args.job_description)
    files = supported_resume_files(args.resume_folder)

    if not 1 <= len(files) <= MAX_FILES:
        print(f"Provide between 1 and {MAX_FILES} resumes.")
        return 1

    documents = []

    for file in files:
        with file.open("rb") as stream:
            documents.append((file.name, stream.read(MAX_FILE_SIZE + 1)))

    async with AsyncGroq(
        api_key=get_api_key(),
        timeout=30.0,
        max_retries=2,
    ) as client:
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
        default=Path("resumes"),
    )

    args = parser.parse_args()

    try:
        return asyncio.run(run(args))

    except (APIError, ValidationError, RuntimeError):
        print("Analysis failed.", file=sys.stderr)
        return 1

    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
