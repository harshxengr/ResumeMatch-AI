import asyncio
from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from docx import Document
from fastapi.testclient import TestClient

from resumematch_ai import api, service
from resumematch_ai.models import (
    JobDescription,
    Resume,
    SkillEvidence,
    SkillRequirement,
)


def create_resume(text: str) -> bytes:
    document = Document()
    document.add_paragraph(text)

    stream = BytesIO()
    document.save(stream)

    return stream.getvalue()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(
        "GROQ_API_KEY",
        "gsk_test_key",
    )

    job_mock = AsyncMock(
        return_value=JobDescription(
            role="Backend Engineer",
            required_skills=[
                SkillRequirement(
                    options=["Python"],
                    evidence="Python developer",
                )
            ],
            preferred_skills=[],
            experience_requirement=None,
        )
    )

    async def extract_resume(client, text):
        skills = []

        if "Python" in text:
            skills.append(
                SkillEvidence(
                    skill="Python",
                    evidence=text,
                    status="used",
                )
            )

        return Resume(
            skills=skills,
            experience=[],
        )

    resume_mock = AsyncMock(side_effect=extract_resume)

    monkeypatch.setattr(
        service,
        "get_job_description",
        job_mock,
    )

    monkeypatch.setattr(
        service,
        "get_resume",
        resume_mock,
    )

    with TestClient(api.app) as test_client:
        yield test_client, job_mock, resume_mock


def test_health_endpoint(client):
    http, _, _ = client

    response = http.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_home_page(client):
    http, _, _ = client

    response = http.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "ResumeMatch AI" in response.text


def test_missing_files(client):
    http, _, _ = client

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
    )

    assert response.status_code == 422


def test_empty_job_description(client):
    http, job_mock, _ = client

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "   "},
        files={
            "files": (
                "resume.docx",
                create_resume("Python developer"),
            )
        },
    )

    assert response.status_code == 400
    job_mock.assert_not_awaited()


def test_successful_analysis(client):
    http, job_mock, resume_mock = client

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
        files={
            "files": (
                "resume.docx",
                create_resume("Experienced Python developer"),
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["results"]) == 1
    assert data["results"][0]["score"] == 100
    assert data["errors"] == []

    job_mock.assert_awaited_once()
    resume_mock.assert_awaited_once()


def test_batch_analysis_sorting(client):
    http, job_mock, resume_mock = client

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
        files=[
            (
                "files",
                (
                    "no_match.docx",
                    create_resume("Java developer"),
                ),
            ),
            (
                "files",
                (
                    "match.docx",
                    create_resume("Python developer"),
                ),
            ),
        ],
    )

    assert response.status_code == 200

    results = response.json()["results"]

    assert results[0]["filename"] == "match.docx"
    assert results[0]["score"] == 100
    assert results[1]["score"] == 0

    job_mock.assert_awaited_once()
    assert resume_mock.await_count == 2


def test_partial_document_failure(client):
    http, _, resume_mock = client

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
        files=[
            (
                "files",
                (
                    "valid.docx",
                    create_resume("Python developer"),
                ),
            ),
            (
                "files",
                ("invalid.pdf", b"invalid content"),
            ),
        ],
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["results"]) == 1
    assert len(data["errors"]) == 1
    assert data["errors"][0]["filename"] == "invalid.pdf"

    resume_mock.assert_awaited_once()


def test_invalid_documents_skip_llm(client):
    http, job_mock, resume_mock = client

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
        files={"files": ("invalid.pdf", b"invalid content")},
    )

    assert response.status_code == 400

    job_mock.assert_not_awaited()
    resume_mock.assert_not_awaited()


def test_upstream_ai_failure(client):
    http, job_mock, _ = client

    job_mock.side_effect = RuntimeError("Model response unavailable")

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
        files={
            "files": (
                "resume.docx",
                create_resume("Python developer"),
            )
        },
    )

    assert response.status_code == 502


def test_analysis_timeout(client, monkeypatch):
    http, job_mock, _ = client

    async def slow_extraction(*args):
        await asyncio.sleep(1)

    job_mock.side_effect = slow_extraction

    monkeypatch.setattr(
        api,
        "ANALYSIS_TIMEOUT",
        0.1,
    )

    response = http.post(
        "/api/v1/analyze",
        data={"job_description": "Python developer"},
        files={
            "files": (
                "resume.docx",
                create_resume("Python developer"),
            )
        },
    )

    assert response.status_code == 504


def test_unsupported_job_requirement(client):
    http, job_mock, resume_mock = client

    job_mock.return_value = JobDescription(
        role="Backend Engineer",
        required_skills=[
            SkillRequirement(
                options=["Docker"],
                evidence="Docker required",
            )
        ],
        preferred_skills=[],
        experience_requirement=None,
    )

    response = http.post(
        "/api/v1/analyze",
        data={
            "job_description": "Python developer",
        },
        files={
            "files": (
                "resume.docx",
                create_resume("Python developer"),
            )
        },
    )

    assert response.status_code == 502
    resume_mock.assert_not_awaited()
