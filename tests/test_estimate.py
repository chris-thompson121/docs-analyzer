"""Tests for the no-network batch cost estimate. No network access."""

from pathlib import Path

from docs_quality_analyzer.config import get_model_pricing
from docs_quality_analyzer.estimate import estimate_batch_cost

PRICING = get_model_pricing("claude-haiku-5-5")


def test_estimate_batch_cost_scales_with_page_count(tmp_path: Path):
    pages = []
    for i in range(3):
        page = tmp_path / f"page{i}.md"
        page.write_text("word " * 200)
        pages.append(page)

    one_page_estimate = estimate_batch_cost(pages[:1], PRICING)
    three_page_estimate = estimate_batch_cost(pages, PRICING)

    assert three_page_estimate.page_count == 3
    assert three_page_estimate.estimated_cost_usd > one_page_estimate.estimated_cost_usd
    # Roughly 3x, not exactly, since the shared system-prompt tokens are
    # the same per call regardless of page length.
    assert three_page_estimate.estimated_cost_usd < one_page_estimate.estimated_cost_usd * 3.5


def test_estimate_batch_cost_empty_list_is_zero():
    estimate = estimate_batch_cost([], PRICING)
    assert estimate.page_count == 0
    assert estimate.estimated_cost_usd == 0.0
