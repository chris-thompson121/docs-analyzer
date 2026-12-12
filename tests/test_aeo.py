"""Tests for AEO scoring: the rules file, the code-measured rules, the
score, the Claude call, and the report. No network access.
"""

from pathlib import Path

import pytest

from docs_quality_analyzer.aeo import (
    AEOResult,
    AEORuleResult,
    build_aeo_result,
    measure_code_rules,
)
from docs_quality_analyzer.config import get_model_pricing
from docs_quality_analyzer.llm_client import aeo_assess_page
from docs_quality_analyzer.models import AEOAssessment, AEORatingLevel
from docs_quality_analyzer.pipeline import process_page
from docs_quality_analyzer.prompts import build_aeo_system
from docs_quality_analyzer.report import render_markdown, to_json_dict
from docs_quality_analyzer.rules_loader import claude_rated_aeo_rules, load_aeo_rules
from docs_quality_analyzer.schemas import build_aeo_schema
from tests.fakes import FakeAnthropicClient, FakeJsonBlock, FakeMessage, fake_aeo_ratings

RULES = load_aeo_rules()
CODE_RULE_IDS = {"aeo-no-gerund-headings", "aeo-bold-emphasis", "aeo-short-paragraphs"}
M, P, F, NA = AEORatingLevel.MEETS, AEORatingLevel.PARTLY, AEORatingLevel.FAILS, AEORatingLevel.NOT_APPLICABLE


def _code(text: str) -> dict:
    return measure_code_rules(text, RULES, word_count=len(text.split()))


# --- the rules file -------------------------------------------------------


def test_rules_file_entries_are_complete_for_how_they_are_judged():
    ids = [rule["id"] for rule in RULES]
    assert len(ids) == len(set(ids)), "duplicate rule ids"
    for rule in RULES:
        assert rule["judged_by"] in {"code", "claude", "not_applicable"}
        if rule["judged_by"] == "claude":
            assert rule["meets"] and rule["partly"] and rule["fails"], rule["id"]
        if rule["judged_by"] == "code":
            assert rule["thresholds"], rule["id"]
        if rule["judged_by"] == "not_applicable":
            assert rule["why"], rule["id"]
    assert {r["id"] for r in RULES if r["judged_by"] == "code"} == CODE_RULE_IDS


def test_aeo_schema_requires_every_claude_rule_and_stays_within_api_limits():
    rule_ids = [r["id"] for r in claude_rated_aeo_rules(RULES)]
    schema = build_aeo_schema(rule_ids)
    ratings = schema["properties"]["ratings"]
    assert ratings["required"] == rule_ids
    assert set(ratings["properties"]) == set(rule_ids)
    text = repr(schema)
    for keyword in ("minimum", "maximum", "minLength", "maxLength", "oneOf", "anyOf"):
        assert f"'{keyword}'" not in text
    # Evidence comes before the rating, so Claude quotes before it decides.
    assert list(ratings["properties"][rule_ids[0]]["properties"]) == ["evidence", "explanation", "rating"]


def test_aeo_prompt_lists_only_claude_rated_rules():
    system = build_aeo_system(RULES)
    assert "aeo-key-info-first" in system
    for rule_id in CODE_RULE_IDS | {"aeo-no-interruptions"}:
        assert rule_id not in system


# --- code-measured rules --------------------------------------------------


def test_gerund_headings_are_counted_and_allowlisted_nouns_are_not():
    text = "# Monitoring overview\n## Create a zone\n## Configuring alerts\n## Troubleshooting\n"
    rating = _code(text)["aeo-no-gerund-headings"]
    assert rating.rating == P  # 1 of 4 = 25%, the partly limit
    assert rating.evidence == "Configuring alerts"


def test_gerund_headings_ignore_comments_inside_code_blocks():
    text = "# Set up\n```bash\n# installing deps\n```\n## Run it\n"
    assert _code(text)["aeo-no-gerund-headings"].rating == M


def test_emphasis_counts_italics_but_not_bold_bullets_or_code():
    filler = "word " * 100  # keeps bold density under the limit
    text = f"* **Bold** item\n\nUse `*glob*` and **this**. {filler}\n\n```\n*not counted*\n```\n"
    rating = _code(text)["aeo-bold-emphasis"]
    assert rating.rating == M, rating.explanation
    assert rating.explanation.startswith("0 italic")

    italic = "This is *really* important and _so_ is this.\n" + "word " * 200
    rating = _code(italic)["aeo-bold-emphasis"]
    assert rating.rating == P  # 2 italic spans: over 0, within 3
    assert rating.evidence == "*really*"


def test_heavy_bold_downgrades_the_emphasis_rating():
    text = " ".join(["**bold**"] * 10) + " " + "word " * 50  # ~17 bold per 100 words
    rating = _code(text)["aeo-bold-emphasis"]
    assert rating.rating == P
    assert "more than the rule allows" in rating.explanation


def test_long_paragraphs_are_counted_but_lists_tables_and_code_are_not():
    long_para = " ".join(["word"] * 90)
    text = (
        f"# Title\n\nShort intro.\n\n{long_para}\n\n"
        + "\n".join(f"- {long_para}" for _ in range(3))
        + f"\n\n| a | b |\n|---|---|\n| {long_para} | x |\n\n```\n{long_para}\n```\n"
    )
    rating = _code(text)["aeo-short-paragraphs"]
    assert rating.rating == P  # exactly one long prose paragraph
    assert "1 of 2 paragraphs" in rating.explanation


def test_page_without_headings_or_prose_marks_those_rules_not_applicable():
    ratings = _code("- just\n- a list\n")
    assert ratings["aeo-no-gerund-headings"].rating == NA
    assert ratings["aeo-short-paragraphs"].rating == NA


# --- scoring ----------------------------------------------------------------


def test_score_counts_meets_partly_fails_and_skips_not_applicable():
    result = AEOResult(
        rules=[
            AEORuleResult("a", "A", "claude", M),
            AEORuleResult("b", "B", "claude", P),
            AEORuleResult("c", "C", "code", F),
            AEORuleResult("d", "D", "not_applicable", NA),
        ]
    )
    assert result.points_possible == 3
    assert result.points_earned == 1.5
    assert result.score == pytest.approx(0.5)


def test_build_aeo_result_keeps_rules_file_order_and_merges_all_sources():
    code = _code("# Title\n\nShort.\n")
    assessment = AEOAssessment.model_validate(fake_aeo_ratings("partly"))
    result = build_aeo_result(RULES, code, assessment)

    assert [r.rule_id for r in result.rules] == [r["id"] for r in RULES]
    na = next(r for r in result.rules if r.rule_id == "aeo-no-interruptions")
    assert na.rating == NA and na.judged_by == "not_applicable"
    assert result.score is not None


def test_no_overall_score_when_claude_ratings_failed():
    result = build_aeo_result(RULES, _code("# Title\n\nShort.\n"), assessment=None)
    assert result.score is None
    assert result.claude_failed
    assert {r.judged_by for r in result.rules} == {"code", "not_applicable"}


# --- the Claude call --------------------------------------------------------


def test_aeo_call_retries_when_a_rule_is_missing():
    missing_one = fake_aeo_ratings(skip=("aeo-plain-words",))
    client = FakeAnthropicClient(
        [FakeMessage(content=[FakeJsonBlock(missing_one)]), FakeMessage(content=[FakeJsonBlock(fake_aeo_ratings())])]
    )

    result = aeo_assess_page(client, "# Page", "claude-haiku-5-5")

    assert result.validation_failed is False
    assert len(client.messages.calls) == 2
    assert "aeo-plain-words" in client.messages.calls[1]["messages"][-1]["content"]


def test_aeo_call_accepts_capitalized_ratings():
    data = fake_aeo_ratings("Meets")
    client = FakeAnthropicClient([FakeMessage(content=[FakeJsonBlock(data)])])

    result = aeo_assess_page(client, "# Page", "claude-haiku-5-5")

    assert all(r.rating == M for r in result.parsed.ratings.values())


# --- pipeline and report -----------------------------------------------------


def test_process_page_adds_an_aeo_section_to_markdown_and_json(tmp_path: Path):
    page = tmp_path / "page.md"
    page.write_text("# Configure alerts\n\nAlerts notify you when a metric crosses a threshold.\n")
    classify = {"page_type": "how-to", "confidence": 0.9, "is_mixed_type": False, "mixed_type_sections": []}
    client = FakeAnthropicClient(
        [
            FakeMessage(content=[FakeJsonBlock(classify)]),
            FakeMessage(content=[FakeJsonBlock({"findings": []})]),
            FakeMessage(content=[FakeJsonBlock(fake_aeo_ratings())]),
        ]
    )

    report = process_page(client, page, "claude-haiku-5-5", get_model_pricing("claude-haiku-5-5"))

    assert len(client.messages.calls) == 3
    assert report.aeo.score == pytest.approx(1.0)
    markdown = render_markdown(report)
    assert "## AEO score" in markdown and "**100%**" in markdown
    data = to_json_dict(report)
    assert data["aeo"]["score"] == 1.0
    assert len(data["aeo"]["rules"]) == len(RULES)


def test_process_page_without_aeo_makes_no_aeo_call(tmp_path: Path):
    page = tmp_path / "page.md"
    page.write_text("# Page\n")
    classify = {"page_type": "how-to", "confidence": 0.9, "is_mixed_type": False, "mixed_type_sections": []}
    client = FakeAnthropicClient(
        [FakeMessage(content=[FakeJsonBlock(classify)]), FakeMessage(content=[FakeJsonBlock({"findings": []})])]
    )

    report = process_page(client, page, "claude-haiku-5-5", get_model_pricing("claude-haiku-5-5"), aeo=False)

    assert report.aeo is None
    assert "AEO" not in render_markdown(report)
    assert to_json_dict(report)["aeo"] is None


# --- evidence verification ---------------------------------------------------


def test_evidence_matching_ignores_case_whitespace_markdown_and_truncation():
    from docs_quality_analyzer.aeo import evidence_is_on_page

    page = "Select **Run query** to see\nresults. It’s `fast`."
    assert evidence_is_on_page("select run query to see results", page)
    assert evidence_is_on_page("It's fast", page)
    assert evidence_is_on_page("Select Run query…", page)
    assert evidence_is_on_page("", page)
    assert not evidence_is_on_page("Click the Run button", page)


def test_report_flags_a_claude_quote_that_is_not_on_the_page():
    data = fake_aeo_ratings()
    data["ratings"]["aeo-plain-words"]["evidence"] = "words that appear nowhere"
    assessment = AEOAssessment.model_validate(data)
    page = "# Title\n\na quote\n"

    result = build_aeo_result(RULES, _code(page), assessment, page)

    flagged = {r.rule_id for r in result.rules if not r.evidence_found}
    assert flagged == {"aeo-plain-words"}


def test_report_explains_why_claude_ratings_failed(tmp_path: Path):
    page = tmp_path / "page.md"
    page.write_text("# Page\n\nText.\n")
    classify = {"page_type": "how-to", "confidence": 0.9, "is_mixed_type": False, "mixed_type_sections": []}
    client = FakeAnthropicClient(
        [
            FakeMessage(content=[FakeJsonBlock(classify)]),
            FakeMessage(content=[FakeJsonBlock({"findings": []})]),
            FakeMessage(content=[FakeJsonBlock({"ratings": {}})], stop_reason="max_tokens"),
        ]
    )

    report = process_page(client, page, "claude-haiku-5-5", get_model_pricing("claude-haiku-5-5"))

    assert report.aeo.score is None
    assert "max_tokens" in to_json_dict(report)["aeo"]["claude_error"]
    assert "max_tokens" in render_markdown(report)


def test_evidence_matching_sees_link_text_and_checks_multi_part_quotes_separately():
    from docs_quality_analyzer.aeo import evidence_is_on_page

    page = "# Setup\n\nGroups alerts into [Davis events](https://x.example/a), into a problem.\n\n## Install\n## Verify\n"
    assert evidence_is_on_page("Groups alerts into Davis events, into a problem", page)
    assert evidence_is_on_page("## Install / ## Verify", page)
    assert not evidence_is_on_page("## Install / ## Uninstall", page)


def test_a_stray_bracket_does_not_swallow_later_lines():
    from docs_quality_analyzer.aeo import evidence_is_on_page

    page = "Press [Esc to exit.\n\n| Error | Fix |\n|---|---|\n| `E1` | [Run the updater](#fix) |\n"
    assert evidence_is_on_page("Run the updater", page)


def test_a_stray_angle_bracket_does_not_swallow_later_lines():
    from docs_quality_analyzer.aeo import evidence_is_on_page

    page = "Use a value < 5.\n\nRun the updater from your shell.\n\nThen press > to continue.\n"
    assert evidence_is_on_page("Run the updater from your shell", page)
