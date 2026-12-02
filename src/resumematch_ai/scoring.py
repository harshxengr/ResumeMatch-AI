import math
import re

from .models import (
    JobDescription,
    MatchResult,
    Resume,
)

SKILL_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "postgres": "postgresql",
    "k8s": "kubernetes",
    "nodejs": "node.js",
    "reactjs": "react",
    "react.js": "react",
}


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def normalize_skill(skill: str) -> str:
    skill = normalize(skill)
    return SKILL_ALIASES.get(skill, skill)


def evidence_exists(evidence: str, document: str) -> bool:
    evidence = normalize(evidence)

    return bool(evidence) and evidence in normalize(document)


def skill_is_mentioned(skill: str, evidence: str) -> bool:
    canonical = normalize_skill(skill)

    variants = {
        canonical,
        normalize(skill),
        *(alias for alias, target in SKILL_ALIASES.items() if target == canonical),
    }

    return any(
        re.search(
            rf"(?<!\w){re.escape(variant)}(?!\w)",
            normalize(evidence),
        )
        for variant in variants
        if variant
    )


def calculate_match(
    filename: str,
    job: JobDescription,
    resume: Resume,
    resume_text: str,
) -> MatchResult:

    verified_skills = {}

    for item in resume.skills:
        if evidence_exists(item.evidence, resume_text) and skill_is_mentioned(
            item.skill, item.evidence
        ):
            verified_skills[normalize_skill(item.skill)] = item

    required = {
        normalize_skill(skill): skill for skill in job.required_skills if skill.strip()
    }

    preferred = {
        normalize_skill(skill): skill
        for skill in job.preferred_skills
        if skill.strip() and normalize_skill(skill) not in required
    }

    matching = []
    missing_required = []
    missing_preferred = []

    for normalized, skill in required.items():
        if normalized in verified_skills:
            matching.append(verified_skills[normalized])
        else:
            missing_required.append(skill)

    for normalized, skill in preferred.items():
        if normalized in verified_skills:
            matching.append(verified_skills[normalized])
        else:
            missing_preferred.append(skill)

    required_coverage = (
        (len(required) - len(missing_required)) / len(required) if required else None
    )

    preferred_coverage = (
        (len(preferred) - len(missing_preferred)) / len(preferred)
        if preferred
        else None
    )

    if required_coverage is not None and preferred_coverage is not None:
        score = (required_coverage * 0.8 + preferred_coverage * 0.2) * 100

    elif required_coverage is not None:
        score = required_coverage * 100

    elif preferred_coverage is not None:
        score = preferred_coverage * 100

    else:
        score = None

    minimum = job.minimum_experience
    years = resume.total_experience_years

    if minimum is None:
        experience_status = "not_specified"

    elif (
        not math.isfinite(minimum)
        or minimum < 0
        or years is None
        or not math.isfinite(years)
        or years < 0
        or not resume.experience_evidence
        or not evidence_exists(
            resume.experience_evidence,
            resume_text,
        )
    ):
        experience_status = "unknown"

    elif years >= minimum:
        experience_status = "met"

    else:
        experience_status = "below_minimum"

    return MatchResult(
        filename=filename,
        score=round(score, 2) if score is not None else None,
        required_skill_coverage=(
            round(required_coverage * 100, 2) if required_coverage is not None else None
        ),
        preferred_skill_coverage=(
            round(preferred_coverage * 100, 2)
            if preferred_coverage is not None
            else None
        ),
        matching_skills=matching,
        missing_required_skills=missing_required,
        missing_preferred_skills=missing_preferred,
        experience_status=experience_status,
    )
