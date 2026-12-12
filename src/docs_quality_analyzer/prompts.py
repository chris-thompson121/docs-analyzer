"""Builds the system prompts for the classify and check steps.

Kept separate from llm_client so the prompt text itself can be tested
(e.g. "does the check prompt mention only the detected type, not all
four") without mocking an API call.

Both builders return a single string. The caller is responsible for
wrapping it in the system block with cache_control -- that's an API
concern, not a prompt-content concern, so it lives in llm_client.py.
"""

from __future__ import annotations

from typing import Optional

from docs_quality_analyzer.models import PageType
from docs_quality_analyzer.rules_loader import (
    load_aeo_rules,
    load_diataxis_rules,
    load_style_rules,
    render_aeo_section,
    render_diataxis_section,
    render_style_section,
)

CLASSIFY_INSTRUCTIONS = (
    "You are reviewing Markdown documentation pages against the Diataxis "
    "framework. Diataxis defines four documentation types, described "
    "below. Classify the page the user provides as the single type it "
    "most resembles, with a confidence from 0 to 1. If one or more "
    "sections of the page clearly belong to a different type than the "
    "page overall, set is_mixed_type to true and list those sections; "
    "otherwise set it to false and leave mixed_type_sections empty."
)

CHECK_INSTRUCTIONS = (
    "You are checking a Markdown documentation page that has already "
    "been classified as the Diataxis type described below. Evaluate the "
    "page against that type's expectations and against the style rules "
    "below. Report every violation you find as a finding. If the page "
    "has no violations, report an empty list of findings -- do not "
    "invent findings to have something to say."
)


AEO_INSTRUCTIONS = (
    "You are rating a Markdown documentation page against answer engine "
    "optimization (AEO) rules: how well both people and AI search tools "
    "can find, understand, and cite it. For each rule below, give a "
    "rating of meets, partly, or fails, using the rule's own description "
    "of each rating. Before the rating, quote the page text that most "
    "supports it as evidence (at most 20 words, copied exactly), then "
    "explain the rating in one sentence. Use not_applicable only when the "
    "page gives the rule nothing to judge, and leave evidence empty in "
    "that case. Rate the page as written; don't reward or penalize it for "
    "its subject or its Diataxis type."
)


def build_aeo_system(aeo_rules: Optional[list[dict]] = None) -> str:
    rules = aeo_rules if aeo_rules is not None else load_aeo_rules()
    return f"{AEO_INSTRUCTIONS}\n\n{render_aeo_section(rules)}"


def build_classify_system(diataxis_rules: Optional[dict] = None) -> str:
    rules = diataxis_rules if diataxis_rules is not None else load_diataxis_rules()
    return f"{CLASSIFY_INSTRUCTIONS}\n\n{render_diataxis_section(rules)}"


def build_check_system(
    page_type: PageType,
    diataxis_rules: Optional[dict] = None,
    style_rules: Optional[list[dict]] = None,
) -> str:
    rules = diataxis_rules if diataxis_rules is not None else load_diataxis_rules()
    style = style_rules if style_rules is not None else load_style_rules()
    return (
        f"{CHECK_INSTRUCTIONS}\n\n"
        f"{render_diataxis_section(rules, page_type)}\n\n"
        f"{render_style_section(style)}"
    )
