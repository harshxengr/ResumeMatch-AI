import pytest
from pydantic import ValidationError

from resumematch_ai.models import (
    JobDescription,
    SkillEvidence,
    SkillRequirement,
)


def test_job_description_validation():
    job = JobDescription(
        role="Backend Engineer",
        required_skills=[
            SkillRequirement(
                options=["Python"],
                evidence="Python required",
            )
        ],
        preferred_skills=[],
        experience_requirement=None,
    )

    assert job.role == "Backend Engineer"
    assert job.required_skills[0].options == ["Python"]


def test_missing_required_fields():
    with pytest.raises(ValidationError):
        JobDescription(role="Engineer")


def test_extra_fields_are_rejected():
    with pytest.raises(ValidationError):
        JobDescription.model_validate(
            {
                "role": "Engineer",
                "required_skills": [],
                "preferred_skills": [],
                "experience_requirement": None,
                "unexpected_field": "invalid",
            }
        )


def test_invalid_skill_status():
    with pytest.raises(ValidationError):
        SkillEvidence.model_validate(
            {
                "skill": "Python",
                "evidence": "Python developer",
                "status": "invalid",
            }
        )
