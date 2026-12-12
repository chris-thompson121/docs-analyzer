"""Computes USD cost from token usage, and rough pre-call estimates.

Two different functions exist on purpose. `compute_actual_cost` works
from real usage the API returned -- it's exact, modulo the pricing table
being current. `estimate_tokens_from_text` and `estimate_request_cost`
approximate cost from word count alone, with no cache and no network
call, because the `estimate` CLI command must never touch the API (see
project policy in the README). The estimate is clearly an approximation;
nothing here pretends otherwise.
"""

from __future__ import annotations

from docs_quality_analyzer.config import ModelPricing
from docs_quality_analyzer.usage import TokenUsage

MTOK = 1_000_000

# Rough, documented approximation used only for pre-call estimates: English
# prose runs a bit over one token per whitespace-separated word on
# Claude's tokenizer. Actual cost always comes from real usage, never this.
WORDS_TO_TOKENS_FACTOR = 1.3


def estimate_tokens_from_text(text: str) -> int:
    return round(len(text.split()) * WORDS_TO_TOKENS_FACTOR)


def _is_long_context(total_input_tokens: int, pricing: ModelPricing) -> bool:
    threshold = pricing.long_context_threshold_tokens
    return threshold is not None and total_input_tokens > threshold


def compute_actual_cost(usage: TokenUsage, pricing: ModelPricing) -> float:
    """Cost in USD for one completed API call, from its real usage.

    Claude Haiku 5.5's pricing depends on total prompt length: a request
    whose total input (cache reads + cache writes + uncached input)
    exceeds its threshold is billed entirely at the higher rates, not
    just the tokens past the threshold -- see config/pricing.yaml.
    """
    long_context = _is_long_context(usage.total_input_tokens, pricing)
    input_rate = pricing.input_per_mtok_long if long_context else pricing.input_per_mtok
    output_rate = pricing.output_per_mtok_long if long_context else pricing.output_per_mtok
    cache_read_rate = (
        (pricing.cache_read_per_mtok_long or pricing.cache_read_per_mtok)
        if long_context
        else pricing.cache_read_per_mtok
    )

    input_cost = usage.input_tokens / MTOK * input_rate
    cache_write_cost = (
        usage.cache_creation_input_tokens / MTOK * input_rate * pricing.cache_write_5m_multiplier
    )
    cache_read_cost = usage.cache_read_input_tokens / MTOK * cache_read_rate
    output_cost = usage.output_tokens / MTOK * output_rate

    return input_cost + cache_write_cost + cache_read_cost + output_cost


def compute_requests_cost(request_usages: list[TokenUsage], pricing: ModelPricing) -> float:
    """Cost in USD for several API requests, priced one request at a time.

    Usage can be summed for reporting, but not for pricing: Haiku 5.5's
    long-context rate depends on each request's own input size. Pricing a
    page's three calls (or a call and its retry) as one summed request
    would push pages over the threshold that no single request crossed.
    """
    return sum(compute_actual_cost(usage, pricing) for usage in request_usages)


def estimate_request_cost(
    input_tokens: int, assumed_output_tokens: int, pricing: ModelPricing
) -> float:
    """Pre-call estimate for one request: no cache yet, so none is assumed."""
    total = input_tokens + assumed_output_tokens
    long_context = _is_long_context(total, pricing)
    input_rate = pricing.input_per_mtok_long if long_context else pricing.input_per_mtok
    output_rate = pricing.output_per_mtok_long if long_context else pricing.output_per_mtok
    return input_tokens / MTOK * input_rate + assumed_output_tokens / MTOK * output_rate
