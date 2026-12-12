"""Tests for the self-contained HTML report (site.py). No network access."""

import json
import re
from pathlib import Path

from docs_quality_analyzer import cli
from docs_quality_analyzer.site import (
    DATA_PLACEHOLDER,
    build_report_data,
    build_site,
    markdown_to_html,
    render_site,
)


def _report(stem: str, score: float = 0.75, evidence: str = "a quote", page_type: str = "how-to") -> dict:
    return {
        "page_path": f"samples\\public\\{stem}.md",
        "model": "claude-haiku-5-5",
        "word_count": 100,
        "page_type": page_type,
        "confidence": 0.9,
        "is_mixed_type": False,
        "mixed_type_sections": [],
        "findings": [
            {"rule_id": "active-voice", "severity": "warning", "location": "Intro",
             "excerpt": "x", "explanation": "y", "suggested_fix": "z"}
        ],
        "cost_usd": 0.01,
        "aeo": {
            "score": score, "points_earned": 3, "points_possible": 4, "claude_validation_failed": False,
            "claude_error": None,
            "rules": [{"rule_id": "aeo-plain-words", "title": "Simple, recognizable words", "judged_by": "claude",
                       "rating": "meets", "evidence": evidence, "explanation": "Fine.", "evidence_found_on_page": True}],
        },
    }


def _write_reports(directory: Path, reports: list[dict]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for r in reports:
        stem = Path(r["page_path"].replace("\\", "/")).stem
        (directory / f"{stem}.json").write_text(json.dumps(r), encoding="utf-8")


def _embedded_data(page: str) -> dict:
    match = re.search(r'<script id="report-data" type="application/json">(.*?)</script>', page, re.S)
    assert match, "data block missing"
    return json.loads(match.group(1))


def test_build_site_writes_one_file_with_all_pages_and_labels(tmp_path: Path):
    _write_reports(tmp_path / "reports", [_report("page-a"), _report("page-b", score=0.5)])
    labels = tmp_path / "labels.csv"
    labels.write_text("path,human_type,human_mixed\nsamples/public/page-a.md,explanation,true\n", encoding="utf-8")
    out = tmp_path / "site" / "index.html"

    count = build_site(tmp_path / "reports", out, labels_path=labels, repo_url="https://github.com/x/y")

    assert count == 2
    data = _embedded_data(out.read_text(encoding="utf-8"))
    assert [p["id"] for p in data["pages"]] == ["page-a", "page-b"]
    assert data["pages"][0]["human_label"] == {"type": "explanation", "mixed": True}
    assert data["pages"][1]["human_label"] is None
    assert data["pages"][0]["path"] == "samples/public/page-a.md"  # Windows separators normalized
    assert data["repo_url"] == "https://github.com/x/y"
    assert len(data["rules"]) == 16  # from rules/aeo.yaml


def test_report_is_self_contained(tmp_path: Path):
    _write_reports(tmp_path / "reports", [_report("page-a")])
    out = tmp_path / "index.html"
    build_site(tmp_path / "reports", out)
    page = out.read_text(encoding="utf-8")

    # No external scripts, styles, fonts, or images: it must work offline.
    assert not re.search(r'<(script|link|img|iframe)[^>]+(src|href)=["\']https?:', page)
    assert "@import" not in page and "url(http" not in page
    assert DATA_PLACEHOLDER not in page


def test_text_from_a_report_cannot_break_out_of_the_data_block(tmp_path: Path):
    hostile = '</script><img src=x onerror=alert(1)>'
    _write_reports(tmp_path / "reports", [_report("page-a", evidence=hostile)])
    out = tmp_path / "index.html"
    build_site(tmp_path / "reports", out)
    page = out.read_text(encoding="utf-8")

    assert hostile not in page
    assert page.count("</script>") == 2  # the data block's and the page script's own closing tags
    assert _embedded_data(page)["pages"][0]["aeo"]["rules"][0]["evidence"] == hostile


def test_markdown_to_html_renders_tables_lists_headings_and_escapes_text():
    md = "# Title\n\nSome **bold** and `code` <b>raw</b>.\n\n- one\n- two\n\n| a | b |\n|---|---|\n| 1 | <i>2</i> |\n"
    html_out = markdown_to_html(md)

    assert "<h3>Title</h3>" in html_out  # shifted down under the section's own heading
    assert "<strong>bold</strong>" in html_out and "<code>code</code>" in html_out
    assert "&lt;b&gt;raw&lt;/b&gt;" in html_out and "<b>raw</b>" not in html_out
    assert "<li>one</li>" in html_out
    assert "<th>a</th>" in html_out and "<td>&lt;i&gt;2&lt;/i&gt;</td>" in html_out
    assert "---" not in html_out


def test_render_site_drops_the_eval_files_top_heading_and_handles_no_eval():
    template = "<html>/*__REPORT_DATA__*/null <!--__EVAL_HTML__--></html>"
    data = build_report_data([_report("page-a")], {}, [], generated="2026-01-01")

    with_eval = render_site(data, "# Evaluation results\n\n## haiku\n- Accuracy: 80%\n", template)
    assert "Evaluation results" not in with_eval and "<h4>haiku</h4>" in with_eval

    without = render_site(data, None, template)
    assert "No page-type evaluation results" in without


def test_site_command_reports_missing_reports_and_builds_otherwise(tmp_path: Path, capsys):
    assert cli.main(["site", str(tmp_path / "empty"), "--out", str(tmp_path / "x.html")]) == 1
    assert "No page reports found" in capsys.readouterr().out

    _write_reports(tmp_path / "reports", [_report("page-a")])
    out = tmp_path / "x.html"
    assert cli.main(["site", str(tmp_path / "reports"), "--out", str(out), "--labels", "", "--eval", ""]) == 0
    assert out.is_file()
