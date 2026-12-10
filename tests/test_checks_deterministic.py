"""Tests for the Step 0 deterministic checks. No network access."""

from docs_quality_analyzer.checks_deterministic import run_deterministic_checks


def _rule_ids(text: str) -> set[str]:
    return {f.rule_id for f in run_deterministic_checks(text).findings}


def test_word_count():
    result = run_deterministic_checks("one two three\nfour five")
    assert result.word_count == 5


def test_empty_heading_detected():
    assert "empty-heading" in _rule_ids("# Title\n\n##\n\nBody text.")


def test_skipped_heading_level_detected():
    assert "skipped-heading-level" in _rule_ids("# Title\n\n### Subsection\n\nBody.")


def test_no_skipped_heading_level_for_normal_progression():
    assert "skipped-heading-level" not in _rule_ids("# Title\n\n## Section\n\n### Sub\n\nBody.")


def test_first_heading_in_document_is_not_flagged():
    # No prior heading to compare against -- starting at H2 is not an error.
    assert "skipped-heading-level" not in _rule_ids("## Section\n\nBody.")


def test_code_block_missing_language_detected():
    text = "Some text.\n\n```\nprint('hi')\n```\n"
    assert "code-block-missing-language" in _rule_ids(text)


def test_code_block_with_language_not_flagged():
    text = "Some text.\n\n```python\nprint('hi')\n```\n"
    assert "code-block-missing-language" not in _rule_ids(text)


def test_heading_like_line_inside_code_block_is_not_flagged():
    # "# comment" inside a fenced shell example must not be read as an H1.
    text = "## Real heading\n\n```bash\n# this is a shell comment\necho hi\n```\n"
    assert "empty-heading" not in _rule_ids(text)
    assert "skipped-heading-level" not in _rule_ids(text)


def test_long_sentence_detected():
    long_sentence = "This is a very long sentence that keeps going and going " + "and going " * 10 + "until it is far too long for a reader to follow easily."
    assert "long-sentence" in _rule_ids(long_sentence)


def test_short_sentence_not_flagged():
    assert "long-sentence" not in _rule_ids("This is a short sentence.")


def test_bare_click_here_link_detected():
    assert "bare-link-text" in _rule_ids("See [click here](https://example.com) for details.")


def test_descriptive_link_not_flagged():
    assert "bare-link-text" not in _rule_ids("See [the API reference](https://example.com) for details.")


def test_multi_action_step_detected():
    text = "1. Open the file and then save it as config.yaml.\n"
    assert "multiple-actions-per-step" in _rule_ids(text)


def test_single_action_step_not_flagged():
    text = "1. Open the file.\n"
    assert "multiple-actions-per-step" not in _rule_ids(text)


def test_multi_action_heuristic_ignores_steps_inside_code_blocks():
    text = "## Steps\n\n```text\n1. Example and then example.\n```\n"
    assert "multiple-actions-per-step" not in _rule_ids(text)
