"""Pre-call cost estimation for a batch of pages. Never calls the API.

Shared by the `estimate` CLI command and `batch`'s confirmation gate, so
both see exactly the same number for the same pages. The estimate uses
estimate_tokens_from_text's word-count approximation, not the API's real
tokenizer -- it's a planning number, not a prediction of the exact bill.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from docs_quality_analyzer.config import ModelPricing
from docs_quality_analyzer.cost import estimate_request_cost, estimate_tokens_from_text
from docs_quality_analyzer.models import PageType
from docs_quality_analyzer.prompts import build_aeo_system, build_check_system, build_classify_system

# Rough, documented assumptions about output size -- actual output varies
# by page and is never used for billing; compute_actual_cost(), fed by
# real usage, is what reports in report.py.
#
# These include thinking tokens: Haiku 5.5, Sonnet 5.5, and Opus 5.5 think
# by default, and thinking is billed as output. Measured on real public
# pages (2026-12-12), whole pages used 5,500-15,000 output tokens across
# all three calls (Haiku thinks more than Sonnet); the visible JSON alone
# is a small fraction of that. These lean toward the high end.
ASSUMED_CLASSIFY_OUTPUT_TOKENS = 1000
ASSUMED_CHECK_OUTPUT_TOKENS = 5000
ASSUMED_AEO_OUTPUT_TOKENS = 6000

# Computed once at import time: the system prompt is the same for every
# page and every call of a given step.
_CLASSIFY_SYSTEM_TOKENS = estimate_tokens_from_text(build_classify_system())
_CHECK_SYSTEM_TOKENS = estimate_tokens_from_text(build_check_system(PageType.HOW_TO))
_AEO_SYSTEM_TOKENS = estimate_tokens_from_text(build_aeo_system())


@dataclass
class BatchEstimate:
    page_count: int
    estimated_cost_usd: float


def estimate_batch_cost(pages: list[Path], pricing: ModelPricing, aeo: bool = True) -> BatchEstimate:
    total = 0.0
    for page in pages:
        page_tokens = estimate_tokens_from_text(page.read_text(encoding="utf-8"))
        classify_input = _CLASSIFY_SYSTEM_TOKENS + page_tokens
        check_input = _CHECK_SYSTEM_TOKENS + page_tokens
        total += estimate_request_cost(classify_input, ASSUMED_CLASSIFY_OUTPUT_TOKENS, pricing)
        total += estimate_request_cost(check_input, ASSUMED_CHECK_OUTPUT_TOKENS, pricing)
        if aeo:
            total += estimate_request_cost(_AEO_SYSTEM_TOKENS + page_tokens, ASSUMED_AEO_OUTPUT_TOKENS, pricing)
    return BatchEstimate(page_count=len(pages), estimated_cost_usd=total)
