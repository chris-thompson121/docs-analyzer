"""Loads the Diataxis and style rules and renders them into prompt text.

Both rules files are plain YAML (rules/diataxis.yaml, rules/style.yaml)
so a reader can edit or replace them without touching code. The classify
and check steps only ever see the rendered text produced here -- there's
no hardcoded rule list in the prompt-building code, which is the point:
swapping in a different style guide is a config change.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml

from docs_quality_analyzer.config import PROJECT_ROOT
from docs_quality_analyzer.models import PageType

RULES_DIR = PROJECT_ROOT / "rules"

_PAGE_TYPE_TO_KEY = {
    PageType.TUTORIAL: "tutorial",
    PageType.HOW_TO: "how_to",
    PageType.REFERENCE: "reference",
    PageType.EXPLANATION: "explanation",
}


def load_diataxis_rules(path: Optional[Path] = None) -> dict:
    with (path or RULES_DIR / "diataxis.yaml").open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_style_rules(path: Optional[Path] = None) -> list[dict]:
    with (path or RULES_DIR / "style.yaml").open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def render_diataxis_section(diataxis_rules: dict, page_type: Optional[PageType] = None) -> str:
    """Render all four types (for classify), or just one (for check)."""
    keys = [_PAGE_TYPE_TO_KEY[page_type]] if page_type else list(_PAGE_TYPE_TO_KEY.values())
    lines: list[str] = []
    for key in keys:
        entry = diataxis_rules[key]
        lines.append(f"### {key.replace('_', '-')}")
        lines.append(f"Reader's need: {entry['reader_need'].strip()}")
        lines.append("Should contain:")
        lines.extend(f"- {item}" for item in entry["should_contain"])
        lines.append("Should not contain:")
        lines.extend(f"- {item}" for item in entry["should_not_contain"])
    return "\n".join(lines)


def load_aeo_rules(path: Optional[Path] = None) -> list[dict]:
    with (path or RULES_DIR / "aeo.yaml").open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def claude_rated_aeo_rules(aeo_rules: list[dict]) -> list[dict]:
    return [rule for rule in aeo_rules if rule["judged_by"] == "claude"]


def render_aeo_section(aeo_rules: list[dict]) -> str:
    """Render only the Claude-rated rules, with what each rating looks like."""
    lines = ["### AEO rules"]
    for rule in claude_rated_aeo_rules(aeo_rules):
        lines.append(f"#### {rule['id']}: {rule['title']}")
        lines.append(rule["guideline"].strip())
        lines.append(f"- meets: {rule['meets']}")
        lines.append(f"- partly: {rule['partly']}")
        lines.append(f"- fails: {rule['fails']}")
    return "\n".join(lines)


def render_style_section(style_rules: list[dict]) -> str:
    lines = ["### Style rules"]
    lines.extend(f"- {rule['id']}: {rule['description']}" for rule in style_rules)
    return "\n".join(lines)
