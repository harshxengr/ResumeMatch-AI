import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from resumematch_ai.llm import get_job_description


def mock_client(content, finish_reason="stop"):
    create = AsyncMock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason=finish_reason,
                    message=SimpleNamespace(
                        content=content,
                    ),
                )
            ]
        )
    )

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )

    return client, create


def test_structured_job_extraction():
    client, create = mock_client(
        """
        {
            "role": "Backend Engineer",
            "required_skills": [
                {
                    "options": ["Python"],
                    "evidence": "Python developer"
                }
            ],
            "preferred_skills": [],
            "experience_requirement": null
        }
        """
    )

    result = asyncio.run(
        get_job_description(
            client,
            "Python developer",
        )
    )

    assert result.role == "Backend Engineer"
    assert result.required_skills[0].options == ["Python"]

    request = create.call_args.kwargs

    assert request["response_format"]["type"] == "json_schema"
    assert request["response_format"]["json_schema"]["strict"]


def test_empty_llm_response():
    client, _ = mock_client("")

    with pytest.raises(
        RuntimeError,
        match="Incomplete response",
    ):
        asyncio.run(get_job_description(client, "Python developer"))


def test_truncated_llm_response():
    client, _ = mock_client(
        '{"role": "Engineer"}',
        finish_reason="length",
    )

    with pytest.raises(RuntimeError):
        asyncio.run(get_job_description(client, "Python developer"))


def test_invalid_llm_json():
    client, _ = mock_client("not valid JSON")

    with pytest.raises(ValidationError):
        asyncio.run(get_job_description(client, "Python developer"))
