"""Tests for discover_markdown_files and process_page. No network access."""

from pathlib import Path

from docs_quality_analyzer.config import get_model_pricing
from docs_quality_analyzer.pipeline import discover_markdown_files, process_page
from tests.fakes import FakeAnthropicClient, FakeMessage, FakeToolUseBlock, FakeUsage

PRICING = get_model_pricing("claude-haiku-5-5")


def test_discover_markdown_files_finds_md_recursively_and_ignores_others(tmp_path: Path):
    (tmp_path / "a.md").write_text("# A")
    (tmp_path / "notes.txt").write_text("not markdown")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "b.md").write_text("# B")

    found = discover_markdown_files(tmp_path)

    assert found == sorted([tmp_path / "a.md", nested / "b.md"])


def _classify_block(page_type="how-to"):
    return FakeToolUseBlock(
        name="classify_page",
        input={"page_type": page_type, "confidence": 0.9, "is_mixed_type": False, "mixed_type_sections": []},
    )


def _check_block(findings=None):
    return FakeToolUseBlock(name="report_findings", input={"findings": findings or []})


def test_process_page_runs_classify_then_check_and_builds_a_report(tmp_path: Path):
    page = tmp_path / "example.md"
    page.write_text("# How to do a thing\n\n1. Do it.\n")

    client = FakeAnthropicClient(
        [
            FakeMessage(content=[_classify_block()], usage=FakeUsage()),
            FakeMessage(content=[_check_block()], usage=FakeUsage()),
        ]
    )

    report = process_page(client, page, "claude-haiku-5-5", PRICING)

    assert report.page_type.value == "how-to"
    assert len(client.messages.calls) == 2  # classify, then check
    assert report.word_count > 0


def test_process_page_skips_check_call_when_classify_fails_validation(tmp_path: Path):
    page = tmp_path / "example.md"
    page.write_text("Some text.\n")

    bad_block = FakeToolUseBlock(
        name="classify_page",
        input={"page_type": "how-to", "confidence": 99, "is_mixed_type": False, "mixed_type_sections": []},
    )
    client = FakeAnthropicClient(
        [
            FakeMessage(content=[bad_block], usage=FakeUsage()),
            FakeMessage(content=[bad_block], usage=FakeUsage()),  # retry, still invalid
        ]
    )

    report = process_page(client, page, "claude-haiku-5-5", PRICING)

    assert report.page_type is None
    assert report.classify_validation_failed is True
    assert len(client.messages.calls) == 2  # classify + its one retry, no check call
