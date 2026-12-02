import pytest
from pydantic import ValidationError

from resumematch_ai.models import JobDescription


def test_job_description_validation():

    job = JobDescription(
        role="Backend Engineer",
        required_skills=["Python"],
        preferred_skills=["Docker"],
        minimum_experience=None,
    )

    assert job.role == "Backend Engineer"
    assert job.required_skills == ["Python"]


def test_missing_required_fields():

    with pytest.raises(ValidationError):
        JobDescription(role="Engineer")


def test_extra_fields_are_rejected():

    with pytest.raises(ValidationError):
        JobDescription(
            role="Engineer",
            required_skills=[],
            preferred_skills=[],
            minimum_experience=None,
            unexpected_field="invalid",
        )
