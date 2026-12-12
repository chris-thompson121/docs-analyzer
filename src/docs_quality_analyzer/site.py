"""Builds a single, self-contained HTML report from per-page JSON reports.

The output is one file with its styles, script, and data inline -- no
network requests, no external libraries -- so it works the same opened from
disk, downloaded, emailed, or served by GitHub Pages.

Data flow: per-page JSON reports (from `check --out` or `batch --out`) plus
rules/aeo.yaml, eval/labels.csv, and eval/RESULTS.md are gathered into one
JSON object, embedded in templates/report.html, and rendered in the browser.
Text from reports (which includes Claude output and quotes from third-party
pages) is only ever inserted with textContent in the page script, never as
HTML, so nothing in a report can inject markup. The one piece of HTML built
here, the eval section, is rendered from Markdown with every text run
escaped.
"""

from __future__ import annotations

import csv
import html
import json
import re
from datetime import date
from pathlib import Path
from typing import Optional

from docs_quality_analyzer.rules_loader import load_aeo_rules

TEMPLATE_PATH = Path(__file__).parent / "templates" / "report.html"
DATA_PLACEHOLDER = "/*__REPORT_DATA__*/null"
EVAL_PLACEHOLDER = "<!--__EVAL_HTML__-->"


def load_page_reports(report_dir: Path) -> list[dict]:
    reports = []
    for path in sorted(report_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "page_path" in data:
            reports.append(data)
    return reports


def load_human_labels(labels_path: Optional[Path]) -> dict[str, dict]:
    """Map page stem -> {"type", "mixed"} from eval/labels.csv, if present."""
    if labels_path is None or not labels_path.is_file():
        return {}
    labels = {}
    with labels_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            labels[Path(row["path"]).stem] = {
                "type": row["human_type"],
                "mixed": row["human_mixed"].strip().lower() == "true",
            }
    return labels


def _inline(text: str) -> str:
    """Escape a Markdown text run, then apply **bold** and `code`."""
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def markdown_to_html(markdown: str) -> str:
    """Render the small Markdown subset eval/RESULTS.md uses: headings, lists, tables, paragraphs."""
    out: list[str] = []
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            # Shift down two levels: the eval section sits under the page's own h2.
            level = min(len(heading.group(1)) + 2, 6)
            out.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head, body = rows[0], rows[1:]
            out.append('<div class="table-wrap"><table><thead><tr>')
            out.extend(f"<th>{_inline(c)}</th>" for c in head)
            out.append("</tr></thead><tbody>")
            for row in body:
                out.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in row) + "</tr>")
            out.append("</tbody></table></div>")
        elif re.match(r"^\s*[-*]\s", line):
            out.append("<ul>")
            while i < len(lines) and re.match(r"^\s*[-*]\s", lines[i]):
                out.append(f"<li>{_inline(re.sub(r'^\s*[-*]\s', '', lines[i]))}</li>")
                i += 1
            out.append("</ul>")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||\s*[-*]\s)", lines[i]):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{_inline(' '.join(para))}</p>")
    return "\n".join(out)


def _page_entry(report: dict, labels: dict[str, dict]) -> dict:
    stem = Path(report["page_path"]).stem
    return {
        "id": stem,
        "path": report["page_path"].replace("\\", "/"),  # reports written on Windows use backslashes
        "model": report["model"],
        "word_count": report["word_count"],
        "page_type": report["page_type"],
        "confidence": report["confidence"],
        "is_mixed_type": report["is_mixed_type"],
        "mixed_type_sections": report["mixed_type_sections"],
        "human_label": labels.get(stem),
        "findings": report["findings"],
        "aeo": report.get("aeo"),
        "cost_usd": report["cost_usd"],
    }


def build_report_data(
    reports: list[dict],
    labels: dict[str, dict],
    aeo_rules: list[dict],
    repo_url: Optional[str] = None,
    generated: Optional[str] = None,
) -> dict:
    return {
        "generated": generated or date.today().isoformat(),
        "repo_url": repo_url,
        "models": sorted({r["model"] for r in reports}),
        "total_cost_usd": round(sum(r["cost_usd"] for r in reports), 4),
        "rules": [
            {
                "id": rule["id"],
                "title": rule["title"],
                "judged_by": rule["judged_by"],
                "guideline": " ".join(rule["guideline"].split()),
            }
            for rule in aeo_rules
        ],
        "pages": [_page_entry(r, labels) for r in reports],
    }


def _embed_json(data: dict) -> str:
    # "</" would end the <script> element early; "<\/" is the same string to JSON.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def render_site(data: dict, eval_markdown: Optional[str] = None, template: Optional[str] = None) -> str:
    page = template if template is not None else TEMPLATE_PATH.read_text(encoding="utf-8")
    if DATA_PLACEHOLDER not in page or EVAL_PLACEHOLDER not in page:
        raise ValueError("report template is missing a placeholder")
    if eval_markdown:
        # The section already has its own title; drop the file's top-level heading.
        eval_markdown = re.sub(r"\A\s*#\s[^\n]*\n", "", eval_markdown)
    eval_html = (
        markdown_to_html(eval_markdown)
        if eval_markdown
        else "<p>No page-type evaluation results were provided.</p>"
    )
    return page.replace(DATA_PLACEHOLDER, _embed_json(data)).replace(EVAL_PLACEHOLDER, eval_html)


def build_site(
    report_dir: Path,
    out_path: Path,
    labels_path: Optional[Path] = None,
    eval_path: Optional[Path] = None,
    repo_url: Optional[str] = None,
) -> int:
    """Write the HTML report; returns the number of pages included."""
    reports = load_page_reports(report_dir)
    if not reports:
        raise ValueError(f"No page reports found in {report_dir}.")
    data = build_report_data(reports, load_human_labels(labels_path), load_aeo_rules(), repo_url)
    eval_markdown = eval_path.read_text(encoding="utf-8") if eval_path and eval_path.is_file() else None
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_site(data, eval_markdown), encoding="utf-8")
    return len(reports)
