"""Shared data shapes for Docs Quality Analyzer's pipeline.

Finding is the one schema every stage produces -- deterministic checks,
the LLM classify step, and the LLM check step. Defining it once here,
rather than per-stage, is what lets the report renderer and the JSON
output treat rule-sourced and model-sourced findings identically without
a conversion step.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator

MAX_EXCERPT_WORDS = 20


def _lowercase_enum(value: object) -> object:
    # Structured outputs don't guarantee the capitalization of enum values
    # (Claude might send "How-to" for "how-to"), per Anthropic's docs. Every
    # enum here is all-lowercase, so normalizing before validation is safe.
    return value.lower() if isinstance(value, str) else value


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    SUGGESTION = "suggestion"


class PageType(str, Enum):
    TUTORIAL = "tutorial"
    HOW_TO = "how-to"
    REFERENCE = "reference"
    EXPLANATION = "explanation"


class Finding(BaseModel):
    rule_id: str
    severity: Severity
    location: str
    excerpt: str
    explanation: str
    suggested_fix: str

    _severity_case = field_validator("severity", mode="before")(_lowercase_enum)

    @field_validator("excerpt")
    @classmethod
    def _truncate_excerpt(cls, value: str) -> str:
        # Enforced here rather than left to the prompt: the spec requires
        # at most 20 words, and the model (or a deterministic check) can't
        # be fully trusted to count correctly on its own.
        words = value.split()
        if len(words) <= MAX_EXCERPT_WORDS:
            return value
        return " ".join(words[:MAX_EXCERPT_WORDS]) + "…"


class MixedTypeSection(BaseModel):
    """A section of a page that reads as a different Diataxis type than the page overall."""

    heading: str
    belongs_to_type: PageType

    _type_case = field_validator("belongs_to_type", mode="before")(_lowercase_enum)


class ClassifyResult(BaseModel):
    """Output of the classify step (Step 1)."""

    page_type: PageType
    confidence: float = Field(ge=0.0, le=1.0)
    is_mixed_type: bool
    mixed_type_sections: list[MixedTypeSection] = Field(default_factory=list)

    _type_case = field_validator("page_type", mode="before")(_lowercase_enum)


class CheckResult(BaseModel):
    """Output of the check step (Step 2): everything the model found wrong."""

    findings: list[Finding] = Field(default_factory=list)


class AEORatingLevel(str, Enum):
    MEETS = "meets"
    PARTLY = "partly"
    FAILS = "fails"
    NOT_APPLICABLE = "not_applicable"


class AEORuleRating(BaseModel):
    """One AEO rule's rating, from Claude or from a code measurement."""

    evidence: str
    explanation: str
    rating: AEORatingLevel

    _rating_case = field_validator("rating", mode="before")(_lowercase_enum)

    @field_validator("evidence")
    @classmethod
    def _truncate_evidence(cls, value: str) -> str:
        words = value.split()
        if len(words) <= MAX_EXCERPT_WORDS:
            return value
        return " ".join(words[:MAX_EXCERPT_WORDS]) + "…"


class AEOAssessment(BaseModel):
    """Output of the AEO step: Claude's rating for each Claude-rated rule, keyed by rule id.

    The structured-output schema makes every rule id a required key, so a
    missing rating can't come back from the API; the key check in
    llm_client.aeo_assess_page is the backstop if the rules file and the
    schema ever drift apart.
    """

    ratings: dict[str, AEORuleRating]
