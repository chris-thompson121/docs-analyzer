"""Tests for assembling and rendering a page report. No network access."""

from docs_quality_analyzer.checks_deterministic import run_deterministic_checks
from docs_quality_analyzer.config import get_model_pricing
from docs_quality_analyzer.llm_client import LLMCallResult
from docs_quality_analyzer.models import CheckResult, ClassifyResult, Finding, PageType, Severity
from docs_quality_analyzer.report import build_page_report, render_markdown, to_json_dict
from docs_quality_analyzer.usage import TokenUsage

PRICING = get_model_pricing("claude-haiku-5-5")


_DEFAULT_CLASSIFY = object()  # sentinel: lets callers pass parsed=None deliberately


def _classify_llm_result(parsed=_DEFAULT_CLASSIFY, validation_failed=False) -> LLMCallResult:
    if parsed is _DEFAULT_CLASSIFY:
        parsed = ClassifyResult(
            page_type=PageType.HOW_TO, confidence=0.8, is_mixed_type=False, mixed_type_sections=[]
        )
    return LLMCallResult(
        model="claude-haiku-5-5",
        parsed=parsed,
        usage=TokenUsage(input_tokens=500, output_tokens=50),
        latency_seconds=0.5,
        validation_failed=validation_failed,
    )


def _check_llm_result(findings=None, validation_failed=False) -> LLMCallResult:
    return LLMCallResult(
        model="claude-haiku-5-5",
        parsed=CheckResult(findings=findings or []),
        usage=TokenUsage(input_tokens=800, output_tokens=100),
        latency_seconds=0.7,
        validation_failed=validation_failed,
    )


def test_build_page_report_combines_all_three_steps():
    deterministic = run_deterministic_checks("# Title\n\nSome body text.")
    report = build_page_report(
        "docs/example.md",
        "claude-haiku-5-5",
        deterministic,
        _classify_llm_result(),
        _check_llm_result(),
        PRICING,
    )

    assert report.page_type == PageType.HOW_TO
    assert report.confidence == 0.8
    assert report.usage.input_tokens == 1300  # 500 + 800
    assert report.latency_seconds == 1.2
    assert report.cost_usd > 0


def test_build_page_report_merges_deterministic_and_llm_findings():
    deterministic = run_deterministic_checks("##\n\nEmpty heading above.")
    llm_finding = Finding(
        rule_id="active-voice",
        severity=Severity.WARNING,
        location="Intro",
        excerpt="Mistakes were made.",
        explanation="Passive voice.",
        suggested_fix="Name who made the mistake.",
    )
    report = build_page_report(
        "docs/example.md",
        "claude-haiku-5-5",
        deterministic,
        _classify_llm_result(),
        _check_llm_result(findings=[llm_finding]),
        PRICING,
    )

    rule_ids = {f.rule_id for f in report.findings}
    assert "empty-heading" in rule_ids  # from Step 0
    assert "active-voice" in rule_ids  # from Step 2


def test_build_page_report_skips_check_step_when_classify_failed():
    deterministic = run_deterministic_checks("Some text.")
    classify = _classify_llm_result(parsed=None, validation_failed=True)
    report = build_page_report(
        "docs/example.md", "claude-haiku-5-5", deterministic, classify, None, PRICING
    )

    assert report.page_type is None
    assert report.classify_validation_failed is True
    assert report.check_validation_failed is False


def test_to_json_dict_is_json_serializable():
    import json

    deterministic = run_deterministic_checks("# Title\n\nBody.")
    report = build_page_report(
        "docs/example.md", "claude-haiku-5-5", deterministic, _classify_llm_result(), _check_llm_result(), PRICING
    )

    # Will raise if anything in the dict isn't JSON-serializable.
    json.dumps(to_json_dict(report))


def test_render_markdown_includes_type_findings_and_cost():
    deterministic = run_deterministic_checks("# Title\n\nBody.")
    report = build_page_report(
        "docs/example.md", "claude-haiku-5-5", deterministic, _classify_llm_result(), _check_llm_result(), PRICING
    )

    markdown = render_markdown(report)

    assert "how-to" in markdown
    assert "No findings." in markdown
    assert "Estimated cost" in markdown


def test_render_markdown_flags_validation_failure():
    deterministic = run_deterministic_checks("Some text.")
    classify = _classify_llm_result(parsed=None, validation_failed=True)
    report = build_page_report(
        "docs/example.md", "claude-haiku-5-5", deterministic, classify, None, PRICING
    )

    markdown = render_markdown(report)
    assert "failed schema validation" in markdown
    assert "could not be determined" in markdown
