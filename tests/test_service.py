import asyncio
from unittest.mock import AsyncMock

from resumematch_ai import service
from resumematch_ai.models import (
    JobDescription,
    Resume,
    SkillRequirement,
)


def test_bounded_concurrency(monkeypatch):
    active_requests = 0
    peak_requests = 0

    async def extract_resume(client, text):
        nonlocal active_requests, peak_requests

        active_requests += 1
        peak_requests = max(
            peak_requests,
            active_requests,
        )

        try:
            await asyncio.sleep(0.01)

            return Resume(
                skills=[],
                experience=[],
            )

        finally:
            active_requests -= 1

    monkeypatch.setattr(
        service,
        "read_uploaded_document",
        lambda filename, content: content.decode(),
    )

    job_mock = AsyncMock(
        return_value=JobDescription(
            role="Engineer",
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

    monkeypatch.setattr(
        service,
        "get_job_description",
        job_mock,
    )

    monkeypatch.setattr(
        service,
        "get_resume",
        extract_resume,
    )

    documents = [(f"resume_{index}.pdf", b"Sample resume") for index in range(5)]

    async def run():
        return await service.analyze_resumes(
            client=None,
            job_text="Python developer",
            documents=documents,
            semaphore=asyncio.Semaphore(2),
        )

    result = asyncio.run(run())

    assert len(result.results) == 5
    assert not result.errors
    assert peak_requests == 2

    job_mock.assert_awaited_once()
