from resumematch_ai.models import (
    JobDescription,
    Resume,
    SkillEvidence,
)
from resumematch_ai.scoring import (
    calculate_match,
    normalize_skill,
)


def test_skill_aliases():

    assert normalize_skill("JS") == "javascript"
    assert normalize_skill("Postgres") == "postgresql"


def test_calculate_match():

    job = JobDescription(
        role="Backend Engineer",
        required_skills=["Python", "Docker"],
        preferred_skills=["Redis"],
        minimum_experience=2,
    )

    resume = Resume(
        skills=[
            SkillEvidence(
                skill="Python",
                evidence="Built applications using Python",
            ),
            SkillEvidence(
                skill="Redis",
                evidence="Implemented Redis caching",
            ),
        ],
        total_experience_years=None,
        experience_evidence=None,
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=resume,
        resume_text="Built applications using Python",
    )

    assert result.score == 40.0
    assert result.missing_required_skills == ["Docker"]
    assert result.missing_preferred_skills == ["Redis"]
    assert result.experience_status == "unknown"


def test_no_skills_specified():

    job = JobDescription(
        role="Engineer",
        required_skills=[],
        preferred_skills=[],
        minimum_experience=None,
    )

    resume = Resume(
        skills=[],
        total_experience_years=None,
        experience_evidence=None,
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=resume,
        resume_text="Sample resume",
    )

    assert result.score is None
