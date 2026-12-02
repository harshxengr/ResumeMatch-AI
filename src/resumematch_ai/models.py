from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExtractionModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SkillRequirement(ExtractionModel):
    options: list[str]
    evidence: str


class ExperienceClaim(ExtractionModel):
    years: float
    scope: str | None
    evidence: str


class JobDescription(ExtractionModel):
    role: str
    required_skills: list[SkillRequirement]
    preferred_skills: list[SkillRequirement]
    experience_requirement: ExperienceClaim | None


class SkillEvidence(ExtractionModel):
    skill: str
    evidence: str
    status: Literal[
        "used",
        "claimed",
        "learning",
        "negative",
        "unknown",
    ]


class Resume(ExtractionModel):
    skills: list[SkillEvidence]
    experience: list[ExperienceClaim]


class RelatedSkill(BaseModel):
    requirement: str
    skill: str
    evidence: str


class MatchResult(BaseModel):
    filename: str

    score: float | None = Field(ge=0, le=100)

    required_skill_coverage: float | None = Field(
        ge=0,
        le=100,
    )

    preferred_skill_coverage: float | None = Field(
        ge=0,
        le=100,
    )

    matching_skills: list[SkillEvidence]
    related_skills: list[RelatedSkill]
    learning_skills: list[SkillEvidence]

    missing_required_skills: list[str]
    missing_preferred_skills: list[str]

    experience_status: Literal[
        "met",
        "below_minimum",
        "unknown",
        "not_specified",
    ]

    verified_experience_years: float | None
    experience_reason: str

    recommendations: list[str]


class AnalysisError(BaseModel):
    filename: str
    message: str


class BatchResult(BaseModel):
    job: JobDescription
    results: list[MatchResult]
    errors: list[AnalysisError]
