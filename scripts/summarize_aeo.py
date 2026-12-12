"""Summarize AEO scores from a directory of per-page JSON reports.

The reports come from `docs-quality-analyzer check --out DIR` or
`batch --out DIR`. The summary shows every page's score, how each rule
fared across all pages, and a page-by-rule grid. Ratings are Claude's
reading of rules/aeo.yaml (plus the code-measured rules); per-rule
evidence and explanations are in each page's own report.

Usage:
    python scripts/summarize_aeo.py out/aeo-run --out eval/AEO_RESULTS.md
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

SYMBOL = {"meets": "✓", "partly": "½", "fails": "✗", "not_applicable": "–"}
POINTS = {"meets": 1.0, "partly": 0.5, "fails": 0.0}


def load_reports(directory: Path) -> list[dict]:
    reports = []
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("aeo"):
            reports.append(data)
    return reports


def render(reports: list[dict]) -> str:
    models = sorted({r["model"] for r in reports})
    rules = [(rule["rule_id"], rule["title"], rule["judged_by"]) for rule in reports[0]["aeo"]["rules"]]
    total_cost = sum(r["cost_usd"] for r in reports)

    lines = [
        "# AEO results",
        "",
        f"{len(reports)} pages scored against `rules/aeo.yaml` on {date.today().isoformat()} "
        f"with {', '.join(models)}. Total cost: ${total_cost:.2f}.",
        "",
        "Each rule is rated meets (1 point), partly (0.5), or fails (0); N/A rules don't count. "
        "Ratings for judgment-based rules are Claude's reading of the rule descriptions in "
        "`rules/aeo.yaml`; three rules are measured by code. Each page's full report, with the "
        "evidence quote and reason for every rating, is produced by "
        "`docs-quality-analyzer check <page> --out <dir>`.",
        "",
        "## Pages",
        "",
        "| Page | Type | Score | Meets | Partly | Fails | N/A | Quotes not found |",
        "|---|---|---|---|---|---|---|---|",
    ]

    def score_key(r: dict) -> float:
        s = r["aeo"]["score"]
        return -1.0 if s is None else s

    for r in sorted(reports, key=score_key, reverse=True):
        aeo = r["aeo"]
        counts = {k: sum(1 for x in aeo["rules"] if x["rating"] == k) for k in SYMBOL}
        missing = sum(1 for x in aeo["rules"] if not x.get("evidence_found_on_page", True))
        score = f"{aeo['score']:.0%}" if aeo["score"] is not None else f"n/a ({aeo.get('claude_error')})"
        lines.append(
            f"| {Path(r['page_path']).stem} | {r['page_type'] or 'unknown'} | {score} | "
            f"{counts['meets']} | {counts['partly']} | {counts['fails']} | {counts['not_applicable']} | {missing} |"
        )

    scored = [r["aeo"]["score"] for r in reports if r["aeo"]["score"] is not None]
    if scored:
        lines += ["", f"Average score: {sum(scored) / len(scored):.0%} across {len(scored)} scored pages."]

    lines += [
        "",
        "## Rules across all pages",
        "",
        "Sorted from the rule pages most often miss to the one they most often meet.",
        "",
        "| Rule | Judged by | Meets | Partly | Fails | N/A | Average |",
        "|---|---|---|---|---|---|---|",
    ]
    rows = []
    for rule_id, title, judged_by in rules:
        ratings = [
            next((x["rating"] for x in r["aeo"]["rules"] if x["rule_id"] == rule_id), None) for r in reports
        ]
        counts = {k: ratings.count(k) for k in SYMBOL}
        rated = [POINTS[x] for x in ratings if x in POINTS]
        average = sum(rated) / len(rated) if rated else None
        rows.append((average if average is not None else 2.0, title, judged_by.replace("_", " "), counts, average))
    for _, title, judged_by, counts, average in sorted(rows, key=lambda row: row[0]):
        avg = f"{average:.0%}" if average is not None else "n/a"
        lines.append(
            f"| {title} | {judged_by} | {counts['meets']} | {counts['partly']} | "
            f"{counts['fails']} | {counts['not_applicable']} | {avg} |"
        )

    lines += [
        "",
        "## Page-by-rule grid",
        "",
        "✓ meets, ½ partly, ✗ fails, – not applicable. Columns are rules, in `rules/aeo.yaml` order:",
        "",
    ]
    lines += [f"{i}. {title}" for i, (_, title, _) in enumerate(rules, start=1)]
    lines += [
        "",
        "| Page | " + " | ".join(str(i) for i in range(1, len(rules) + 1)) + " |",
        "|---|" + "---|" * len(rules),
    ]
    for r in sorted(reports, key=lambda r: Path(r["page_path"]).stem):
        by_id = {x["rule_id"]: x["rating"] for x in r["aeo"]["rules"]}
        cells = [SYMBOL.get(by_id.get(rule_id, ""), " ") for rule_id, _, _ in rules]
        lines.append(f"| {Path(r['page_path']).stem} | " + " | ".join(cells) + " |")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("directory", help="Directory of per-page JSON reports.")
    parser.add_argument("--out", default="eval/AEO_RESULTS.md")
    args = parser.parse_args(argv)

    reports = load_reports(Path(args.directory))
    if not reports:
        print(f"No reports with an AEO section in {args.directory}.")
        return 1
    Path(args.out).write_text(render(reports), encoding="utf-8")
    print(f"Wrote {args.out} ({len(reports)} pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
