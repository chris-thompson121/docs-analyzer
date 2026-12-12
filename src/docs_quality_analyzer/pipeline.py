"""The end-to-end pipeline for one page, and finding Markdown pages on disk.

process_page is the one code path both the `check` and `batch` CLI
commands call -- a page checked individually must behave identically to
the same page checked as part of a batch.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from docs_quality_analyzer.aeo import measure_code_rules
from docs_quality_analyzer.checks_deterministic import run_deterministic_checks
from docs_quality_analyzer.config import ModelPricing
from docs_quality_analyzer.llm_client import aeo_assess_page, check_page, classify_page
from docs_quality_analyzer.report import PageReport, build_page_report
from docs_quality_analyzer.rules_loader import load_aeo_rules


def discover_markdown_files(directory: Path) -> list[Path]:
    return sorted(directory.rglob("*.md"))


def process_page(client: Any, page_path: Path, model: str, pricing: ModelPricing, aeo: bool = True) -> PageReport:
    text = page_path.read_text(encoding="utf-8")
    deterministic = run_deterministic_checks(text)

    classify_result = classify_page(client, text, model)

    check_result = None
    if classify_result.parsed is not None:
        check_result = check_page(client, text, classify_result.parsed.page_type, model)

    # AEO doesn't depend on the page type, so it runs even if classify failed.
    aeo_rules = load_aeo_rules() if aeo else None
    aeo_code = measure_code_rules(text, aeo_rules, deterministic.word_count) if aeo else None
    aeo_call = aeo_assess_page(client, text, model, aeo_rules) if aeo else None

    return build_page_report(
        str(page_path), model, deterministic, classify_result, check_result, pricing,
        aeo_rules=aeo_rules, aeo_code=aeo_code, aeo_call=aeo_call, page_text=text,
    )
