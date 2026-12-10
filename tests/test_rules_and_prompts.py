"""Tests for rules loading and prompt rendering. No network access."""

from docs_quality_analyzer.models import PageType
from docs_quality_analyzer.prompts import build_check_system, build_classify_system
from docs_quality_analyzer.rules_loader import load_diataxis_rules, load_style_rules


def test_diataxis_rules_file_has_all_four_types():
    rules = load_diataxis_rules()
    assert set(rules.keys()) == {"tutorial", "how_to", "reference", "explanation"}
    for entry in rules.values():
        assert entry["reader_need"]
        assert entry["should_contain"]
        assert entry["should_not_contain"]


def test_style_rules_file_has_at_least_fifteen_rules_with_unique_ids():
    rules = load_style_rules()
    ids = [r["id"] for r in rules]
    assert len(rules) >= 15
    assert len(ids) == len(set(ids))


def test_classify_system_mentions_all_four_types():
    system_text = build_classify_system()
    for type_key in ["tutorial", "how-to", "reference", "explanation"]:
        assert type_key in system_text


def test_check_system_mentions_only_the_given_type_and_style_rules():
    system_text = build_check_system(PageType.TUTORIAL)
    assert "### tutorial" in system_text
    assert "### reference" not in system_text
    assert "### Style rules" in system_text
    assert "active-voice" in system_text
