import math
import re

from .models import (
    ExperienceClaim,
    JobDescription,
    Resume,
    SkillEvidence,
    SkillRequirement,
)

SKILL_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "postgres": "postgresql",
    "k8s": "kubernetes",
    "nodejs": "node.js",
    "reactjs": "react",
    "react.js": "react",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "amazon web services": "aws",
    "google cloud platform": "gcp",
    "continuous integration": "ci",
    "large language models": "llm",
    "large language model": "llm",
    "llms": "llm",
}

# Directional relationships:
# requirement -> potentially relevant resume skills.
# These relationships are not treated as equivalence.
RELATED_SKILLS = {
    "sql": {"postgresql", "mysql", "sqlite"},
    "rest api": {"fastapi", "flask", "django rest framework"},
    "containerization": {"docker", "podman"},
    "cloud computing": {"aws", "azure", "gcp"},
    "ci": {"github actions", "jenkins", "gitlab ci"},
    "deep learning": {"pytorch", "tensorflow"},
    "llm": {"groq", "openai api", "hugging face"},
    "caching": {"redis", "memcached"},
    "container orchestration": {"kubernetes"},
}

SCOPE_ALIASES = {
    "backend development": "backend engineering",
    "back-end development": "backend engineering",
    "back-end engineering": "backend engineering",
}

NEGATIVE_CONTEXT = re.compile(
    r"\b(?:no|not|never|without|lack|lacks|lacking|"
    r"unfamiliar|haven't|hasn't|don't|doesn't)\b",
    re.IGNORECASE,
)

LEARNING_CONTEXT = re.compile(
    r"\b(?:currently learning|still learning|"
    r"learning about|learning to use|beginner|studying|"
    r"planning to|plan to|interested in learning|"
    r"want to learn|hoping to learn)\b|^learning\b",
    re.IGNORECASE,
)

DURATION_PATTERN = re.compile(
    r"(?<![\w.])"
    r"(\d+(?:\.\d+)?)\s*"
    r"(years?|yrs?|months?|mos?)\b",
    re.IGNORECASE,
)

AMBIGUOUS_DURATION = re.compile(
    r"\d\s*(?:-|–|—|to)\s*\d|"
    r"\d\s*\+|"
    r"\b(?:about|approximately|roughly|over|"
    r"more than|less than|up to|at most)\b",
    re.IGNORECASE,
)


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def normalize_skill(skill: str) -> str:
    skill = normalize(skill)
    return SKILL_ALIASES.get(skill, skill)


def normalize_scope(scope: str) -> str:
    scope = normalize(scope)
    return SCOPE_ALIASES.get(scope, scope)


def contains_term(term: str, text: str) -> bool:
    term = normalize(term)

    if not term:
        return False

    # Prevent Java matching JavaScript,
    # C matching C++, and JS matching Node.js.
    pattern = (
        rf"(?<![\w+#.]){re.escape(term)}"
        rf"(?![\w+#]|\.[\w])"
    )

    return re.search(pattern, normalize(text)) is not None


def skill_is_mentioned(skill: str, evidence: str) -> bool:
    canonical = normalize_skill(skill)

    variants = {
        canonical,
        normalize(skill),
        *(alias for alias, target in SKILL_ALIASES.items() if target == canonical),
    }

    return any(contains_term(variant, evidence) for variant in variants)


def evidence_exists(evidence: str, document: str) -> bool:
    evidence = normalize(evidence)

    if not evidence:
        return False

    pattern = rf"(?<!\w){re.escape(evidence)}(?!\w)"

    return re.search(pattern, normalize(document)) is not None


def source_contexts(
    evidence: str,
    document: str,
) -> list[str]:
    passages = re.split(
        r"[\r\n]+|(?<=[.!?])\s+",
        document,
    )

    return [
        passage.strip() for passage in passages if evidence_exists(evidence, passage)
    ]


def requirement_label(
    requirement: SkillRequirement,
) -> str:
    return " OR ".join(requirement.options)


def validate_job(
    job: JobDescription,
    job_text: str,
) -> None:
    for requirement in [
        *job.required_skills,
        *job.preferred_skills,
    ]:
        if not requirement.options or any(
            not option.strip() for option in requirement.options
        ):
            raise RuntimeError("AI extracted an empty skill requirement.")

        if not evidence_exists(
            requirement.evidence,
            job_text,
        ):
            raise RuntimeError("AI extracted an unsupported job requirement.")

        if not all(
            skill_is_mentioned(
                option,
                requirement.evidence,
            )
            for option in requirement.options
        ):
            raise RuntimeError("Job skill is missing from its source evidence.")

        if len(requirement.options) > 1 and not re.search(
            r"\bor\b",
            requirement.evidence,
            re.IGNORECASE,
        ):
            raise RuntimeError("Alternative requirement is not supported.")

    if job.experience_requirement is not None:
        if not experience_is_grounded(
            job.experience_requirement,
            job_text,
            minimum=True,
        ):
            raise RuntimeError("Unsupported job experience requirement.")


def get_verified_skills(
    resume: Resume,
    resume_text: str,
) -> tuple[
    dict[str, SkillEvidence],
    dict[str, SkillEvidence],
]:
    verified = {}
    learning = {}

    for item in resume.skills:
        if not skill_is_mentioned(
            item.skill,
            item.evidence,
        ):
            continue

        if item.status in {"negative", "unknown"}:
            continue

        canonical = normalize_skill(item.skill)

        for context in source_contexts(
            item.evidence,
            resume_text,
        ):
            if NEGATIVE_CONTEXT.search(context):
                continue

            learning_context = bool(LEARNING_CONTEXT.search(context))

            grounded = item.model_copy(update={"evidence": context})

            if item.status == "learning" or learning_context:
                learning[canonical] = grounded.model_copy(update={"status": "learning"})
                continue

            existing = verified.get(canonical)

            if existing is None or (
                item.status == "used" and existing.status == "claimed"
            ):
                verified[canonical] = grounded

    # Do not report an already demonstrated skill
    # as only a learning-stage skill.
    for skill in verified:
        learning.pop(skill, None)

    return verified, learning


def find_related_skill(
    requirement: str,
    verified: dict[str, SkillEvidence],
) -> SkillEvidence | None:
    canonical = normalize_skill(requirement)

    for skill in sorted(RELATED_SKILLS.get(canonical, set())):
        if skill in verified:
            return verified[skill]

    return None


def explicit_years(
    text: str,
    *,
    minimum: bool = False,
) -> float | None:
    if AMBIGUOUS_DURATION.search(text):
        return None

    if not minimum and re.search(
        r"\bat least\b",
        text,
        re.IGNORECASE,
    ):
        return None

    matches = DURATION_PATTERN.findall(text)

    # Avoid ambiguous excerpts with several durations.
    if len(matches) != 1:
        return None

    amount, unit = matches[0]
    years = float(amount)

    if unit.casefold().startswith(("month", "mo")):
        years /= 12

    return years


def experience_is_grounded(
    claim: ExperienceClaim,
    document: str,
    *,
    minimum: bool = False,
) -> bool:
    if not math.isfinite(claim.years) or claim.years < 0:
        return False

    if claim.scope is not None:
        if not contains_term(
            claim.scope,
            claim.evidence,
        ):
            return False

    extracted_years = explicit_years(
        claim.evidence,
        minimum=minimum,
    )

    if extracted_years is None or not math.isclose(
        extracted_years,
        claim.years,
        rel_tol=1e-6,
        abs_tol=1e-6,
    ):
        return False

    for context in source_contexts(
        claim.evidence,
        document,
    ):
        if NEGATIVE_CONTEXT.search(context):
            continue

        context_years = explicit_years(
            context,
            minimum=minimum,
        )

        if context_years is not None and math.isclose(
            context_years,
            claim.years,
            rel_tol=1e-6,
            abs_tol=1e-6,
        ):
            return True

    return False
