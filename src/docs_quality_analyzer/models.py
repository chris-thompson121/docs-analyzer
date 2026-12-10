"""Shared data shapes for Docs Quality Analyzer's pipeline.

Finding is the one schema every stage produces -- deterministic checks,
the LLM classify step, and the LLM check step. Defining it once here,
rather than per-stage, is what lets the report renderer and the JSON
output treat rule-sourced and model-sourced findings identically without
a conversion step.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, field_validator

MAX_EXCERPT_WORDS = 20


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
