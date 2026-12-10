"""Tool (JSON schema) definitions for the classify and check steps.

Each schema is hand-written to match a pydantic model in models.py field
for field, rather than generated from the model with
.model_json_schema(). Generating it would save a few lines but would
also hand the model Pydantic's $defs/$ref structure and default titles
instead of descriptions written to be read by Claude -- for a two-tool
file, writing it out directly is clearer to both of us.

Both tools are always called with tool_choice forcing that exact tool
(see llm_client.py), so Claude has no option to respond with prose
instead of a structured call.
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

CLASSIFY_TOOL = {
    "name": "classify_page",
    "description": (
        "Record the Diataxis classification of a documentation page: its "
        "type, confidence, and whether any sections belong to a "
        "different type."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "page_type": {
                "type": "string",
                "enum": _PAGE_TYPES,
                "description": "The Diataxis type the page most resembles overall.",
            },
            "confidence": {
                "type": "number",
                "minimum": 0,
                "maximum": 1,
                "description": "Confidence in page_type, from 0 (guessing) to 1 (certain).",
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
    },
}

CHECK_TOOL = {
    "name": "report_findings",
    "description": (
        "Report every finding from checking a documentation page against "
        "its Diataxis type rules and the style guide. Call this even if "
        "there are no findings, with an empty findings array."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "findings": {
                "type": "array",
                "items": _FINDING_SCHEMA,
                "description": "One entry per rule violation found on the page.",
            },
        },
        "required": ["findings"],
        "additionalProperties": False,
    },
}
