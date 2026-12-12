"""JSON schemas for the classify and check steps' structured outputs.

Each schema is sent in `output_config.format` (see llm_client.py), so the
API constrains Claude's reply to JSON that matches it. They're
hand-written to match a pydantic model in models.py field for field,
rather than generated with .model_json_schema(). Generating them would
save a few lines but would send Pydantic's $defs/$ref structure and
default titles instead of descriptions written to be read by Claude.

Structured outputs accept only a subset of JSON Schema: no `minimum` or
`maximum`, for example. A range like confidence's 0-1 is stated in the
description for Claude and enforced by pydantic on the way back.
"""

from __future__ import annotations

_PAGE_TYPES = ["tutorial", "how-to", "reference", "explanation"]

_FINDING_SCHEMA = {
    "type": "object",
    "properties": {
        "rule_id": {
            "type": "string",
            "description": "Short id of the violated rule, e.g. 'active-voice' or a Diataxis rule like 'tutorial-no-alternatives'.",
        },
        "severity": {
            "type": "string",
            "enum": ["error", "warning", "suggestion"],
            "description": "error: actively wrong or misleading. warning: likely to confuse readers. suggestion: a polish opportunity.",
        },
        "location": {
            "type": "string",
            "description": "Where the issue occurs, e.g. a heading name or a line range.",
        },
        "excerpt": {
            "type": "string",
            "description": "A direct quote from the page, at most 20 words, showing the issue.",
        },
        "explanation": {
            "type": "string",
            "description": "One sentence explaining why this is a problem.",
        },
        "suggested_fix": {
            "type": "string",
            "description": "A concrete suggested fix, specific enough for the author to apply directly.",
        },
    },
    "required": ["rule_id", "severity", "location", "excerpt", "explanation", "suggested_fix"],
    "additionalProperties": False,
}

CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "page_type": {
            "type": "string",
            "enum": _PAGE_TYPES,
            "description": "The Diataxis type the page most resembles overall.",
        },
        "confidence": {
            "type": "number",
            "description": "Confidence in page_type, from 0 (guessing) to 1 (certain). Must be between 0 and 1.",
        },
        "is_mixed_type": {
            "type": "boolean",
            "description": "True if one or more sections clearly belong to a different type than page_type.",
        },
        "mixed_type_sections": {
            "type": "array",
            "description": "Sections that belong to a different type. Empty if is_mixed_type is false.",
            "items": {
                "type": "object",
                "properties": {
                    "heading": {
                        "type": "string",
                        "description": "The heading or location of the mismatched section.",
                    },
                    "belongs_to_type": {
                        "type": "string",
                        "enum": _PAGE_TYPES,
                        "description": "The type this section actually reads as.",
                    },
                },
                "required": ["heading", "belongs_to_type"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["page_type", "confidence", "is_mixed_type", "mixed_type_sections"],
    "additionalProperties": False,
}

CHECK_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": _FINDING_SCHEMA,
            "description": "One entry per rule violation found on the page. Empty if there are none.",
        },
    },
    "required": ["findings"],
    "additionalProperties": False,
}


def build_aeo_schema(rule_ids: list[str]) -> dict:
    """One required property per Claude-rated AEO rule, built from rules/aeo.yaml.

    Making every rule a required key (rather than an array of ratings)
    means the API itself guarantees each rule gets exactly one rating.
    Within a rating, evidence and explanation come before rating: with
    structured outputs, properties are generated in schema order, so
    Claude writes down its evidence before committing to a verdict.
    """
    rating_schema = {
        "type": "object",
        "properties": {
            "evidence": {
                "type": "string",
                "description": "An exact quote from the page, at most 20 words, that best supports the rating. Empty if not_applicable.",
            },
            "explanation": {
                "type": "string",
                "description": "One sentence explaining the rating.",
            },
            "rating": {
                "type": "string",
                "enum": ["meets", "partly", "fails", "not_applicable"],
                "description": "Use the rule's own description of meets, partly, and fails.",
            },
        },
        "required": ["evidence", "explanation", "rating"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "ratings": {
                "type": "object",
                "properties": {rule_id: rating_schema for rule_id in rule_ids},
                "required": list(rule_ids),
                "additionalProperties": False,
            },
        },
        "required": ["ratings"],
        "additionalProperties": False,
    }
