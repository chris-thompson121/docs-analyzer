"""Smoke tests for the synthetic sample pages and SKILL.md. No network access."""

from pathlib import Path

import yaml

from docs_quality_analyzer.checks_deterministic import run_deterministic_checks
from docs_quality_analyzer.config import PROJECT_ROOT

SAMPLES_DIR = PROJECT_ROOT / "samples" / "synthetic"
SKILL_PATH = PROJECT_ROOT / "skills" / "docs-quality" / "SKILL.md"


def _front_matter(text: str) -> dict:
    assert text.startswith("---\n"), "expected YAML front matter at the top of the file"
    _, fm_text, _rest = text.split("---\n", 2)
    return yaml.safe_load(fm_text)


def test_synthetic_samples_directory_has_sixteen_pages():
    pages = sorted(SAMPLES_DIR.glob("*.md"))
    assert len(pages) == 16


def test_synthetic_samples_are_marked_synthetic_in_front_matter():
    for page in SAMPLES_DIR.glob("*.md"):
        fm = _front_matter(page.read_text(encoding="utf-8"))
        assert fm.get("synthetic") is True, f"{page.name} missing synthetic: true"


def test_synthetic_samples_have_four_per_type_including_one_mixed_each():
    # 12 pure pages (3 per type) + 4 mixed pages (1 per type) = 4 per type, 16 total.
    counts: dict[str, int] = {}
    mixed_count = 0
    for page in SAMPLES_DIR.glob("*.md"):
        fm = _front_matter(page.read_text(encoding="utf-8"))
        counts[fm["diataxis_type"]] = counts.get(fm["diataxis_type"], 0) + 1
        if fm.get("mixed"):
            mixed_count += 1
    assert counts == {"tutorial": 4, "how-to": 4, "reference": 4, "explanation": 4}
    assert mixed_count == 4


def test_synthetic_samples_run_through_deterministic_checks_without_error():
    for page in SAMPLES_DIR.glob("*.md"):
        result = run_deterministic_checks(page.read_text(encoding="utf-8"))
        assert result.word_count > 0


def test_skill_file_has_name_and_description_front_matter():
    fm = _front_matter(SKILL_PATH.read_text(encoding="utf-8"))
    assert fm["name"] == "docs-quality"
    assert fm.get("description")


def test_skill_file_mentions_all_four_diataxis_types_and_the_style_checklist():
    text = SKILL_PATH.read_text(encoding="utf-8").lower()
    for word in ["tutorial", "how-to", "reference", "explanation", "active-voice"]:
        assert word in text
