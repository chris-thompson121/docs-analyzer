"""Command-line entry point for Docs Quality Analyzer.

Three commands share the pipeline in pipeline.py: `check` (one page),
`batch` (a directory, with a cost-confirmation gate), and `estimate` (a
directory, no API calls at all). `eval` is added once the evaluation
harness exists.

Error handling: anthropic's typed exceptions are caught here, at the
boundary with the user, and turned into a one-line message -- nowhere
else in the codebase needs to know what an APIStatusError looks like.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import anthropic

from docs_quality_analyzer.client_factory import build_client
from docs_quality_analyzer.config import get_model_pricing, resolve_model
from docs_quality_analyzer.estimate import estimate_batch_cost
from docs_quality_analyzer.pipeline import discover_markdown_files, process_page
from docs_quality_analyzer.report import PageReport, render_markdown, to_json_dict

CONFIRMATION_THRESHOLD_PAGES = 5


def confirm_batch_run(
    page_count: int,
    estimated_cost_usd: float,
    auto_yes: bool,
    input_func: Any = input,
) -> bool:
    """True if a batch run should proceed.

    Project policy: a run that would call the API on more than 5 pages
    must show the estimated cost and ask for confirmation, unless --yes
    was passed. Runs of 5 pages or fewer proceed without asking --
    the spend is small enough that a prompt would just be friction.
    """
    if auto_yes or page_count <= CONFIRMATION_THRESHOLD_PAGES:
        return True
    print(f"This will call the API for {page_count} pages. Estimated cost: ${estimated_cost_usd:.4f}")
    answer = input_func("Proceed? [y/N] ")
    return answer.strip().lower() in ("y", "yes")


def _format_api_error(exc: Exception) -> str:
    if isinstance(exc, anthropic.AuthenticationError):
        return "Authentication failed -- check your ANTHROPIC_API_KEY."
    if isinstance(exc, anthropic.RateLimitError):
        return "Rate limited by the API even after automatic retries. Try again later."
    if isinstance(exc, anthropic.APIConnectionError):
        return "Could not connect to the Claude API. Check your network connection."
    if isinstance(exc, anthropic.APIStatusError):
        return f"Claude API error ({exc.status_code}): {exc.message}"
    return f"Unexpected error calling the Claude API: {exc}"


def _write_report(report: PageReport, out_dir: Path) -> None:
    stem = Path(report.page_path).stem
    (out_dir / f"{stem}.json").write_text(
        json.dumps(to_json_dict(report), indent=2), encoding="utf-8"
    )
    (out_dir / f"{stem}.md").write_text(render_markdown(report), encoding="utf-8")


def cmd_check(args: argparse.Namespace) -> int:
    model = resolve_model(args.model)
    pricing = get_model_pricing(model)
    page = Path(args.page)
    if not page.is_file():
        print(f"No such file: {page}")
        return 1

    client = build_client()
    try:
        report = process_page(client, page, model, pricing)
    except Exception as exc:  # noqa: BLE001 -- surfaced as a clear one-liner, see below
        print(_format_api_error(exc))
        return 1

    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        _write_report(report, out_dir)
        print(f"Wrote report to {out_dir}")
    elif args.format == "json":
        print(json.dumps(to_json_dict(report), indent=2))
    else:
        print(render_markdown(report))
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    model = resolve_model(args.model)
    pricing = get_model_pricing(model)
    pages = discover_markdown_files(Path(args.directory))
    if not pages:
        print(f"No Markdown files found under {args.directory}.")
        return 0

    batch_estimate = estimate_batch_cost(pages, pricing)
    if not confirm_batch_run(batch_estimate.page_count, batch_estimate.estimated_cost_usd, args.yes):
        print("Aborted.")
        return 1

    client = build_client()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    total_cost = 0.0
    failures = 0
    for page in pages:
        try:
            report = process_page(client, page, model, pricing)
        except Exception as exc:  # noqa: BLE001 -- one bad page shouldn't stop the batch
            print(f"{page}: {_format_api_error(exc)}")
            failures += 1
            continue
        _write_report(report, out_dir)
        total_cost += report.cost_usd
        type_label = report.page_type.value if report.page_type else "unknown"
        print(f"{page}: {type_label} -- ${report.cost_usd:.4f}")

    succeeded = len(pages) - failures
    print(f"Processed {succeeded}/{len(pages)} pages. Total cost: ${total_cost:.4f}")
    return 1 if failures else 0


def cmd_estimate(args: argparse.Namespace) -> int:
    model = resolve_model(args.model)
    pricing = get_model_pricing(model)
    pages = discover_markdown_files(Path(args.directory))
    if not pages:
        print(f"No Markdown files found under {args.directory}.")
        return 0

    batch_estimate = estimate_batch_cost(pages, pricing)
    print(f"{batch_estimate.page_count} page(s), model={model}")
    print(f"Estimated cost: ${batch_estimate.estimated_cost_usd:.4f}")
    print("This is an approximation from word counts, not the API's own tokenizer -- actual cost may differ.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docs-quality-analyzer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Check a single Markdown page.")
    check_parser.add_argument("page")
    check_parser.add_argument("--model", default="haiku", help="Short name (haiku, sonnet, opus) or full model ID.")
    check_parser.add_argument("--format", choices=["md", "json"], default="md")
    check_parser.add_argument("--out", default=None, help="Directory to write the report to, instead of stdout.")
    check_parser.set_defaults(func=cmd_check)

    batch_parser = subparsers.add_parser("batch", help="Check every Markdown page under a directory.")
    batch_parser.add_argument("directory")
    batch_parser.add_argument("--model", default="haiku")
    batch_parser.add_argument("--out", default="out")
    batch_parser.add_argument("--yes", action="store_true", help="Skip the cost confirmation prompt.")
    batch_parser.set_defaults(func=cmd_batch)

    estimate_parser = subparsers.add_parser(
        "estimate", help="Estimate token cost for a directory. Makes no API calls."
    )
    estimate_parser.add_argument("directory")
    estimate_parser.add_argument("--model", default="haiku")
    estimate_parser.set_defaults(func=cmd_estimate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
