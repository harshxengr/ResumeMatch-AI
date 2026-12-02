from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExtractionModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class JobDescription(ExtractionModel):
    role: str
    required_skills: list[str]
    preferred_skills: list[str]
    minimum_experience: float | None


class SkillEvidence(ExtractionModel):
    skill: str
    evidence: str


class Resume(ExtractionModel):
    skills: list[SkillEvidence]
    total_experience_years: float | None
    experience_evidence: str | None


class MatchResult(BaseModel):
    filename: str

    score: float | None = Field(ge=0, le=100)

    required_skill_coverage: float | None
    preferred_skill_coverage: float | None

    matching_skills: list[SkillEvidence]
    missing_required_skills: list[str]
    missing_preferred_skills: list[str]

    experience_status: Literal[
        "met",
        "below_minimum",
        "unknown",
        "not_specified",
    ]


class AnalysisError(BaseModel):
    filename: str
    message: str


class BatchResult(BaseModel):
    job: JobDescription
    results: list[MatchResult]
    errors: list[AnalysisError]
