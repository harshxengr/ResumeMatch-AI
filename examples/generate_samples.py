from pathlib import Path

from docx import Document

BASE_DIR = Path(__file__).resolve().parent
RESUME_DIR = BASE_DIR / "resumes"

JOB_DESCRIPTION = """
Backend AI Engineer

Required skills:
- Python
- FastAPI
- PostgreSQL
- Docker

Preferred skills:
- Redis
- GitHub Actions

Minimum experience: 2 years of backend engineering experience.
""".strip()

SAMPLES = {
    "sample_backend_engineer.docx": [
        "Fictional Backend Engineer",
        "3 years of backend engineering experience.",
        "Built REST APIs using Python and FastAPI.",
        "Designed relational databases using PostgreSQL.",
        "Containerized applications using Docker.",
        "Implemented Redis caching.",
        "Automated testing using GitHub Actions.",
    ],
    "sample_junior_developer.docx": [
        "Fictional Junior Developer",
        "1 year of backend engineering experience.",
        "Developed Python applications using FastAPI.",
        "Built database integrations using PostgreSQL.",
    ],
    "sample_data_analyst.docx": [
        "Fictional Data Analyst",
        "2 years of data analysis experience.",
        "Analyzed datasets using Python and Pandas.",
        "Created reports using Excel and Power BI.",
    ],
    "sample_learning_developer.docx": [
        "Fictional Learning Developer",
        "Built Python applications using FastAPI.",
        "Currently learning Redis.",
        "No experience with Docker.",
        "Interested in learning PostgreSQL.",
    ],
    "sample_related_skills.docx": [
        "Fictional Software Developer",
        "Developed Python applications using Flask.",
        "Designed relational databases using MySQL.",
        "Containerized applications using Podman.",
        "Automated CI workflows using Jenkins.",
    ],
}


def main() -> None:
    RESUME_DIR.mkdir(parents=True, exist_ok=True)

    (BASE_DIR / "job-description.txt").write_text(
        JOB_DESCRIPTION + "\n",
        encoding="utf-8",
    )

    for filename, paragraphs in SAMPLES.items():
        document = Document()

        for paragraph in paragraphs:
            document.add_paragraph(paragraph)

        document.save(RESUME_DIR / filename)

    print("Synthetic sample documents created successfully.")


if __name__ == "__main__":
    main()
