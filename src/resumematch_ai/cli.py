import argparse
from pathlib import Path

from groq import Groq

from .config import get_api_key
from .document_reader import read_document, read_text, supported_resume_files
from .llm import get_job_description, get_match, get_resume


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare resumes with a job description."
    )
    parser.add_argument(
        "--job-description",
        type=Path,
        required=True,
        help="Text file containing the job description.",
    )
    parser.add_argument(
        "--resume-folder",
        type=Path,
        default=Path("resumes"),
        help="Folder containing PDF or DOCX resumes.",
    )
    args = parser.parse_args()

    client = Groq(api_key=get_api_key())
    job_text = read_text(args.job_description)
    job = get_job_description(client, job_text)
    resume_files = supported_resume_files(args.resume_folder)

    if not resume_files:
        print(f"No PDF or DOCX resumes found in {args.resume_folder}")
        return 1

    results = []
    for file_path in resume_files:
        print(f"Reading {file_path.name}...")
        resume_text = read_document(file_path)
        resume = get_resume(client, resume_text)
        match = get_match(client, job, resume)
        results.append((resume.name or file_path.name, match))

    results.sort(key=lambda result: result[1].score, reverse=True)

    print("\nResume match results:")
    for name, match in results:
        print(f"\n{name}: {match.score:.1f}%")
        print(match.details.model_dump_json(indent=2))

    return 0
