import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from resumematch_ai.llm import get_job_description


def test_structured_job_extraction():

    create = AsyncMock(
        return_value=SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason="stop",
                    message=SimpleNamespace(
                        content="""
                        {
                            "role": "Backend Engineer",
                            "required_skills": ["Python"],
                            "preferred_skills": [],
                            "minimum_experience": null
                        }
                        """
                    ),
                )
            ]
        )
    )

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )

    result = asyncio.run(get_job_description(client, "Python developer"))

    assert result.role == "Backend Engineer"
    assert result.required_skills == ["Python"]

    request = create.call_args.kwargs

    assert request["response_format"]["type"] == "json_schema"
    assert request["response_format"]["json_schema"]["strict"]
