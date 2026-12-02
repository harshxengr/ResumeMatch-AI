import pytest

from resumematch_ai.matching import (
    experience_is_grounded,
    get_verified_skills,
    normalize_skill,
    skill_is_mentioned,
    validate_job,
)
from resumematch_ai.models import (
    ExperienceClaim,
    JobDescription,
    Resume,
    SkillEvidence,
    SkillRequirement,
)


@pytest.mark.parametrize(
    ("skill", "expected"),
    [
        ("JS", "javascript"),
        ("Postgres", "postgresql"),
        ("K8s", "kubernetes"),
        ("REST APIs", "rest api"),
        ("  PYTHON  ", "python"),
    ],
)
def test_normalize_skill(skill, expected):
    assert normalize_skill(skill) == expected


@pytest.mark.parametrize(
    ("skill", "evidence", "expected"),
    [
        ("Java", "JavaScript developer", False),
        ("C", "C++ developer", False),
        ("C", "C# developer", False),
        ("JavaScript", "Node.js developer", False),
        ("Python", "Built Python applications.", True),
        ("PostgreSQL", "Used Postgres.", True),
    ],
)
def test_skill_boundaries(
    skill,
    evidence,
    expected,
):
    assert (
        skill_is_mentioned(
            skill,
            evidence,
        )
        == expected
    )


@pytest.mark.parametrize(
    ("text", "status"),
    [
        ("No experience with Docker.", "negative"),
        ("No experience with Docker.", "claimed"),
        ("Currently learning Docker.", "learning"),
        ("Currently learning Docker.", "used"),
        ("Planning to use Docker.", "claimed"),
    ],
)
def test_non_competency_does_not_match(
    text,
    status,
):
    resume = Resume(
        skills=[
            SkillEvidence.model_validate(
                {
                    "skill": "Docker",
                    "evidence": text,
                    "status": status,
                }
            )
        ],
        experience=[],
    )

    verified, _ = get_verified_skills(
        resume,
        text,
    )

    assert "docker" not in verified


def test_shortened_negative_evidence():
    resume = Resume(
        skills=[
            SkillEvidence(
                skill="Docker",
                evidence="Docker",
                status="claimed",
            )
        ],
        experience=[],
    )

    verified, _ = get_verified_skills(
        resume,
        "No experience with Docker.",
    )

    assert "docker" not in verified


def test_hallucinated_skill_evidence():
    resume = Resume(
        skills=[
            SkillEvidence(
                skill="Docker",
                evidence="Built Docker containers.",
                status="used",
            )
        ],
        experience=[],
    )

    verified, _ = get_verified_skills(
        resume,
        "Built Python applications.",
    )

    assert verified == {}


def test_learning_skill_is_reported_separately():
    resume = Resume(
        skills=[
            SkillEvidence(
                skill="Redis",
                evidence="Currently learning Redis.",
                status="learning",
            )
        ],
        experience=[],
    )

    verified, learning = get_verified_skills(
        resume,
        "Currently learning Redis.",
    )

    assert "redis" not in verified
    assert "redis" in learning


def test_job_requirement_grounding():
    job = JobDescription(
        role="Developer",
        required_skills=[
            SkillRequirement(
                options=["Docker"],
                evidence="Docker required",
            )
        ],
        preferred_skills=[],
        experience_requirement=None,
    )

    with pytest.raises(RuntimeError):
        validate_job(
            job,
            "Python developer",
        )


def test_valid_alternative_requirement():
    text = "Proficiency in Python or Java."

    job = JobDescription(
        role="Developer",
        required_skills=[
            SkillRequirement(
                options=["Python", "Java"],
                evidence=text,
            )
        ],
        preferred_skills=[],
        experience_requirement=None,
    )

    validate_job(job, text)


def test_invalid_alternative_requirement():
    text = "Proficiency in Python and Java."

    job = JobDescription(
        role="Developer",
        required_skills=[
            SkillRequirement(
                options=["Python", "Java"],
                evidence=text,
            )
        ],
        preferred_skills=[],
        experience_requirement=None,
    )

    with pytest.raises(RuntimeError):
        validate_job(job, text)


@pytest.mark.parametrize(
    ("years", "evidence", "expected"),
    [
        (2, "2 years of experience.", True),
        (5, "1 year of experience.", False),
        (0.5, "6 months of experience.", True),
        (3, "3+ years of experience.", False),
        (4, "2-4 years of experience.", False),
        (2, "12 years of experience.", False),
    ],
)
def test_numeric_experience_grounding(
    years,
    evidence,
    expected,
):
    claim = ExperienceClaim(
        years=years,
        scope=None,
        evidence=evidence,
    )

    assert (
        experience_is_grounded(
            claim,
            evidence,
        )
        == expected
    )
