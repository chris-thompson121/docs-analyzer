"""Tests for cost calculation, including Haiku's long-context pricing tier.
No network access -- pricing comes from config/pricing.yaml.
"""

import pytest

from docs_quality_analyzer.config import get_model_pricing
from docs_quality_analyzer.cost import (
    compute_actual_cost,
    estimate_request_cost,
    estimate_tokens_from_text,
)
from docs_quality_analyzer.usage import TokenUsage

HAIKU = get_model_pricing("claude-haiku-5-5")
SONNET = get_model_pricing("claude-sonnet-5-5")


def test_estimate_tokens_from_text_is_proportional_to_word_count():
    assert estimate_tokens_from_text("one two three four five") == round(5 * 1.3)


def test_compute_actual_cost_basic_input_and_output():
    # Stay under Haiku's 100,000-token long-context threshold so this
    # exercises the base rate, not the long-context tier.
    usage = TokenUsage(input_tokens=10_000, output_tokens=10_000)
    cost = compute_actual_cost(usage, HAIKU)
    expected = 10_000 / 1_000_000 * HAIKU.input_per_mtok + 10_000 / 1_000_000 * HAIKU.output_per_mtok
    assert cost == expected


def test_compute_actual_cost_includes_cache_write_and_read():
    usage = TokenUsage(
        input_tokens=0,
        output_tokens=0,
        cache_creation_input_tokens=10_000,
        cache_read_input_tokens=10_000,
    )
    cost = compute_actual_cost(usage, HAIKU)
    expected = (
        10_000 / 1_000_000 * HAIKU.input_per_mtok * HAIKU.cache_write_5m_multiplier
        + 10_000 / 1_000_000 * HAIKU.cache_read_per_mtok
    )
    assert cost == expected


def test_compute_actual_cost_uses_long_context_rates_above_threshold():
    # Haiku's threshold is 100,000 total input tokens; total here is 150,000.
    usage = TokenUsage(input_tokens=150_000, output_tokens=1000)
    cost = compute_actual_cost(usage, HAIKU)
    expected = 150_000 / 1_000_000 * HAIKU.input_per_mtok_long + 1000 / 1_000_000 * HAIKU.output_per_mtok_long
    assert cost == expected


def test_compute_actual_cost_uses_base_rates_below_threshold():
    usage = TokenUsage(input_tokens=50_000, output_tokens=1000)
    cost = compute_actual_cost(usage, HAIKU)
    expected = 50_000 / 1_000_000 * HAIKU.input_per_mtok + 1000 / 1_000_000 * HAIKU.output_per_mtok
    assert cost == expected


def test_compute_actual_cost_sonnet_has_no_long_context_tier():
    # Sonnet's pricing.yaml entry has no long_context_threshold_tokens --
    # a huge request must still use the standard rate, not raise.
    usage = TokenUsage(input_tokens=500_000, output_tokens=1000)
    cost = compute_actual_cost(usage, SONNET)
    expected = 500_000 / 1_000_000 * SONNET.input_per_mtok + 1000 / 1_000_000 * SONNET.output_per_mtok
    assert cost == expected


def test_estimate_request_cost_matches_actual_cost_with_no_cache():
    cost = estimate_request_cost(10_000, 500, HAIKU)
    usage = TokenUsage(input_tokens=10_000, output_tokens=500)
    assert cost == compute_actual_cost(usage, HAIKU)


def test_long_context_rate_is_decided_per_request_not_on_summed_usage():
    from docs_quality_analyzer.cost import compute_actual_cost, compute_requests_cost
    from docs_quality_analyzer.usage import TokenUsage

    pricing = get_model_pricing("claude-haiku-5-5")
    one_request = TokenUsage(input_tokens=70_000, output_tokens=1_000)  # under the 100k threshold

    per_request = compute_requests_cost([one_request] * 3, pricing)
    summed = compute_actual_cost(one_request + one_request + one_request, pricing)  # 210k: wrongly long-context

    assert per_request == pytest.approx(3 * compute_actual_cost(one_request, pricing))
    assert per_request < summed / 4
