import pytest

from resumematch_ai.models import (
    ExperienceClaim,
    JobDescription,
    Resume,
    SkillEvidence,
    SkillRequirement,
)
from resumematch_ai.scoring import calculate_match


def requirement(*options):
    return SkillRequirement(
        options=list(options),
        evidence=" or ".join(options),
    )


def skill(name, evidence):
    return SkillEvidence(
        skill=name,
        evidence=evidence,
        status="used",
    )


def test_calculate_match():
    job = JobDescription(
        role="Backend Engineer",
        required_skills=[
            requirement("Python"),
            requirement("Docker"),
        ],
        preferred_skills=[
            requirement("Redis"),
        ],
        experience_requirement=None,
    )

    resume = Resume(
        skills=[
            skill(
                "Python",
                "Built applications using Python",
            ),
            skill(
                "Redis",
                "Implemented Redis caching",
            ),
        ],
        experience=[],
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


def test_no_skills_specified():
    job = JobDescription(
        role="Engineer",
        required_skills=[],
        preferred_skills=[],
        experience_requirement=None,
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=Resume(skills=[], experience=[]),
        resume_text="Sample resume",
    )

    assert result.score is None


@pytest.mark.parametrize(
    "matched_skill",
    ["Python", "Java"],
)
def test_alternative_requirement(matched_skill):
    job = JobDescription(
        role="Engineer",
        required_skills=[
            requirement("Python", "Java"),
        ],
        preferred_skills=[],
        experience_requirement=None,
    )

    text = f"Built applications using {matched_skill}."

    resume = Resume(
        skills=[skill(matched_skill, text)],
        experience=[],
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=resume,
        resume_text=text,
    )

    assert result.score == 100
    assert result.missing_required_skills == []


def test_related_skill_does_not_inflate_score():
    job = JobDescription(
        role="Engineer",
        required_skills=[requirement("SQL")],
        preferred_skills=[],
        experience_requirement=None,
    )

    text = "Designed databases using PostgreSQL."

    resume = Resume(
        skills=[skill("PostgreSQL", text)],
        experience=[],
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=resume,
        resume_text=text,
    )

    assert result.score == 0
    assert result.missing_required_skills == ["SQL"]
    assert len(result.related_skills) == 1
    assert result.related_skills[0].skill == "PostgreSQL"


def test_duplicate_skill_requirements():
    job = JobDescription(
        role="Engineer",
        required_skills=[
            requirement("Python"),
            requirement("python"),
            requirement("Docker"),
        ],
        preferred_skills=[
            requirement("Python"),
        ],
        experience_requirement=None,
    )

    text = "Developed Python applications."

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=Resume(
            skills=[skill("Python", text)],
            experience=[],
        ),
        resume_text=text,
    )

    assert result.score == 50
    assert result.preferred_skill_coverage is None


@pytest.mark.parametrize(
    ("years", "scope", "expected"),
    [
        (3, "backend engineering", "met"),
        (1, "backend engineering", "below_minimum"),
        (3, "data analysis", "unknown"),
        (3, "backend development", "met"),
    ],
)
def test_relevant_experience(
    years,
    scope,
    expected,
):
    job = JobDescription(
        role="Backend Engineer",
        required_skills=[],
        preferred_skills=[],
        experience_requirement=ExperienceClaim(
            years=2,
            scope="backend engineering",
            evidence="2 years of backend engineering experience.",
        ),
    )

    text = f"{years} years of {scope} experience."

    resume = Resume(
        skills=[],
        experience=[
            ExperienceClaim(
                years=years,
                scope=scope,
                evidence=text,
            )
        ],
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=resume,
        resume_text=text,
    )

    assert result.experience_status == expected


def test_experience_claims_are_not_summed():
    job = JobDescription(
        role="Backend Engineer",
        required_skills=[],
        preferred_skills=[],
        experience_requirement=ExperienceClaim(
            years=4,
            scope="backend engineering",
            evidence="4 years of backend engineering experience.",
        ),
    )

    first = "2 years of backend engineering experience."
    second = "3 years of backend engineering experience."

    resume = Resume(
        skills=[],
        experience=[
            ExperienceClaim(
                years=2,
                scope="backend engineering",
                evidence=first,
            ),
            ExperienceClaim(
                years=3,
                scope="backend engineering",
                evidence=second,
            ),
        ],
    )

    result = calculate_match(
        filename="resume.pdf",
        job=job,
        resume=resume,
        resume_text=f"{first}\n{second}",
    )

    assert result.verified_experience_years == 3
    assert result.experience_status == "below_minimum"
