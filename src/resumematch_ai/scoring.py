from typing import Literal

from .matching import (
    experience_is_grounded,
    find_related_skill,
    get_verified_skills,
    normalize_scope,
    normalize_skill,
    requirement_label,
)
from .models import (
    JobDescription,
    MatchResult,
    RelatedSkill,
    Resume,
    SkillEvidence,
    SkillRequirement,
)

ExperienceStatus = Literal[
    "met",
    "below_minimum",
    "unknown",
    "not_specified",
]


def unique_requirements(
    requirements: list[SkillRequirement],
) -> dict[frozenset[str], SkillRequirement]:
    return {
        frozenset(
            normalize_skill(option) for option in requirement.options if option.strip()
        ): requirement
        for requirement in requirements
        if any(option.strip() for option in requirement.options)
    }


def evaluate_experience(
    job: JobDescription,
    resume: Resume,
    resume_text: str,
) -> tuple[ExperienceStatus, float | None, str]:
    requirement = job.experience_requirement

    if requirement is None:
        return (
            "not_specified",
            None,
            "No minimum experience was specified.",
        )

    valid_years = []

    for claim in resume.experience:
        if not experience_is_grounded(
            claim,
            resume_text,
        ):
            continue

        if requirement.scope is None:
            # Only compare explicitly general experience.
            if claim.scope is None:
                valid_years.append(claim.years)

        elif claim.scope is not None:
            if normalize_scope(claim.scope) == normalize_scope(requirement.scope):
                valid_years.append(claim.years)

    if not valid_years:
        return (
            "unknown",
            None,
            "No verified experience duration with a comparable scope was found.",
        )

    # Do not sum potentially overlapping experience claims.
    years = max(valid_years)

    if years >= requirement.years:
        return (
            "met",
            years,
            "The documented experience meets the stated minimum.",
        )

    return (
        "below_minimum",
        years,
        "The documented comparable experience is below the stated minimum.",
    )


def calculate_coverage(
    matched: int,
    total: int,
) -> float | None:
    if total == 0:
        return None

    return matched / total


def calculate_score(
    required_coverage: float | None,
    preferred_coverage: float | None,
) -> float | None:
    if required_coverage is not None and preferred_coverage is not None:
        return round(
            (required_coverage * 0.8 + preferred_coverage * 0.2) * 100,
            2,
        )

    if required_coverage is not None:
        return round(required_coverage * 100, 2)

    if preferred_coverage is not None:
        return round(preferred_coverage * 100, 2)

    return None


def generate_recommendations(
    missing_required: list[str],
    missing_preferred: list[str],
    experience_status: ExperienceStatus,
) -> list[str]:
    recommendations = []

    for skill in missing_required:
        recommendations.append(
            f"Prioritize {skill}. If you already possess "
            "this competency, add truthful supporting "
            "evidence. Otherwise, develop it through "
            "practical work."
        )

    for skill in missing_preferred:
        recommendations.append(
            f"Consider developing or documenting {skill} as a preferred competency."
        )

    if experience_status == "unknown":
        recommendations.append(
            "Clarify the duration and scope of your relevant professional experience."
        )

    elif experience_status == "below_minimum":
        recommendations.append(
            "The documented experience is below the "
            "stated requirement. Do not inflate it."
        )

    if not recommendations:
        recommendations.append(
            "No additional skill gaps were identified from "
            "the extracted requirements. Review whether the "
            "requirements and supporting evidence are complete."
        )

    return recommendations


def calculate_match(
    filename: str,
    job: JobDescription,
    resume: Resume,
    resume_text: str,
) -> MatchResult:
    verified, learning = get_verified_skills(
        resume,
        resume_text,
    )

    required = unique_requirements(job.required_skills)

    preferred = {
        key: requirement
        for key, requirement in unique_requirements(job.preferred_skills).items()
        if key not in required
    }

    matching: dict[str, SkillEvidence] = {}
    related: list[RelatedSkill] = []

    missing_required = []
    missing_preferred = []

    def match_group(
        requirement: SkillRequirement,
        missing: list[str],
    ) -> bool:
        for option in requirement.options:
            canonical = normalize_skill(option)

            if canonical in verified:
                matching[canonical] = verified[canonical]
                return True

        label = requirement_label(requirement)
        missing.append(label)

        for option in requirement.options:
            related_skill = find_related_skill(
                option,
                verified,
            )

            if related_skill is not None:
                related.append(
                    RelatedSkill(
                        requirement=label,
                        skill=related_skill.skill,
                        evidence=related_skill.evidence,
                    )
                )
                break

        return False

    required_matched = sum(
        match_group(requirement, missing_required) for requirement in required.values()
    )

    preferred_matched = sum(
        match_group(requirement, missing_preferred)
        for requirement in preferred.values()
    )

    required_coverage = calculate_coverage(
        required_matched,
        len(required),
    )

    preferred_coverage = calculate_coverage(
        preferred_matched,
        len(preferred),
    )

    score = calculate_score(
        required_coverage,
        preferred_coverage,
    )

    (
        experience_status,
        experience_years,
        experience_reason,
    ) = evaluate_experience(
        job,
        resume,
        resume_text,
    )

    relevant_skills = {skill for group in [*required, *preferred] for skill in group}

    return MatchResult(
        filename=filename,
        score=score,
        required_skill_coverage=(
            round(required_coverage * 100, 2) if required_coverage is not None else None
        ),
        preferred_skill_coverage=(
            round(preferred_coverage * 100, 2)
            if preferred_coverage is not None
            else None
        ),
        matching_skills=list(matching.values()),
        related_skills=related,
        learning_skills=[
            item for skill, item in learning.items() if skill in relevant_skills
        ],
        missing_required_skills=missing_required,
        missing_preferred_skills=missing_preferred,
        experience_status=experience_status,
        verified_experience_years=experience_years,
        experience_reason=experience_reason,
        recommendations=generate_recommendations(
            missing_required,
            missing_preferred,
            experience_status,
        ),
    )
