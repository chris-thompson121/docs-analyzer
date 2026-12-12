"""Command-line entry point for Docs Quality Analyzer.

Four commands share the pipeline in pipeline.py and evaluation.py:
`check` (one page), `batch` (a directory, with a cost-confirmation
gate), `estimate` (a directory, no API calls at all), and `eval`
(classify-step accuracy against hand labels, also behind the
confirmation gate).

Error handling: anthropic's typed exceptions are caught here, at the
boundary with the user, and turned into a one-line message -- nowhere
else in the codebase needs to know what an APIStatusError looks like.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import anthropic

from docs_quality_analyzer.client_factory import build_client
from docs_quality_analyzer.config import get_model_pricing, resolve_model
from docs_quality_analyzer.confirmation import confirm_batch_run
from docs_quality_analyzer.estimate import estimate_batch_cost
from docs_quality_analyzer.evaluation import (
    compute_metrics,
    estimate_eval_cost,
    evaluate_model,
    load_labels,
    render_results_markdown,
)
from docs_quality_analyzer.pipeline import discover_markdown_files, process_page
from docs_quality_analyzer.report import PageReport, render_markdown, to_json_dict
from docs_quality_analyzer.site import build_site

__all__ = ["main", "build_parser", "confirm_batch_run"]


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
        report = process_page(client, page, model, pricing, aeo=not args.no_aeo)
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

    batch_estimate = estimate_batch_cost(pages, pricing, aeo=not args.no_aeo)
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
            report = process_page(client, page, model, pricing, aeo=not args.no_aeo)
        except Exception as exc:  # noqa: BLE001 -- one bad page shouldn't stop the batch
            print(f"{page}: {_format_api_error(exc)}")
            failures += 1
            continue
        _write_report(report, out_dir)
        total_cost += report.cost_usd
        type_label = report.page_type.value if report.page_type else "unknown"
        aeo_label = ""
        if report.aeo is not None:
            aeo_label = f", AEO {report.aeo.score:.0%}" if report.aeo.score is not None else ", AEO n/a"
        print(f"{page}: {type_label}{aeo_label} -- ${report.cost_usd:.4f}")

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

    batch_estimate = estimate_batch_cost(pages, pricing, aeo=not args.no_aeo)
    print(f"{batch_estimate.page_count} page(s), model={model}")
    print(f"Estimated cost: ${batch_estimate.estimated_cost_usd:.4f}")
    print("This is an approximation from word counts, not the API's own tokenizer -- actual cost may differ.")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    models = [resolve_model(m.strip()) for m in args.models.split(",")]
    pricing_by_model = {m: get_model_pricing(m) for m in models}
    labels = load_labels(Path(args.labels))
    if not labels:
        print(f"No labels found in {args.labels}.")
        return 0

    estimated_cost = estimate_eval_cost(labels, models, pricing_by_model)
    total_calls = len(labels) * len(models)
    if not confirm_batch_run(total_calls, estimated_cost, args.yes):
        print("Aborted.")
        return 1

    client = build_client()
    all_results = {}
    metrics_by_model = {}
    for model in models:
        try:
            results = evaluate_model(client, labels, model, pricing_by_model[model])
        except Exception as exc:  # noqa: BLE001 -- surfaced per model, other models still run
            print(f"{model}: {_format_api_error(exc)}")
            continue
        all_results[model] = results
        metrics = compute_metrics(model, results)
        metrics_by_model[model] = metrics
        print(f"{model}: accuracy={metrics.accuracy:.1%} cost=${metrics.total_cost_usd:.4f}")

    if not metrics_by_model:
        return 1

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_results_markdown(all_results, metrics_by_model), encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


def cmd_site(args: argparse.Namespace) -> int:
    try:
        count = build_site(
            Path(args.report_dir),
            Path(args.out),
            labels_path=Path(args.labels) if args.labels else None,
            eval_path=Path(args.eval) if args.eval else None,
            repo_url=args.repo_url,
        )
    except ValueError as exc:
        print(exc)
        return 1
    print(f"Wrote {args.out} ({count} pages)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docs-quality-analyzer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Check a single Markdown page.")
    check_parser.add_argument("page")
    check_parser.add_argument("--model", default="haiku", help="Short name (haiku, sonnet, opus) or full model ID.")
    check_parser.add_argument("--format", choices=["md", "json"], default="md")
    check_parser.add_argument("--out", default=None, help="Directory to write the report to, instead of stdout.")
    check_parser.add_argument("--no-aeo", action="store_true", help="Skip the AEO score (saves one API call per page).")
    check_parser.set_defaults(func=cmd_check)

    batch_parser = subparsers.add_parser("batch", help="Check every Markdown page under a directory.")
    batch_parser.add_argument("directory")
    batch_parser.add_argument("--model", default="haiku")
    batch_parser.add_argument("--out", default="out")
    batch_parser.add_argument("--yes", action="store_true", help="Skip the cost confirmation prompt.")
    batch_parser.add_argument("--no-aeo", action="store_true", help="Skip the AEO score (saves one API call per page).")
    batch_parser.set_defaults(func=cmd_batch)

    estimate_parser = subparsers.add_parser(
        "estimate", help="Estimate token cost for a directory. Makes no API calls."
    )
    estimate_parser.add_argument("directory")
    estimate_parser.add_argument("--model", default="haiku")
    estimate_parser.add_argument("--no-aeo", action="store_true", help="Estimate without the AEO step.")
    estimate_parser.set_defaults(func=cmd_estimate)

    eval_parser = subparsers.add_parser(
        "eval", help="Score classify-step accuracy against hand labels in a CSV."
    )
    eval_parser.add_argument("--labels", default="eval/labels.csv")
    eval_parser.add_argument("--models", default="haiku", help="Comma-separated short names or full model IDs.")
    eval_parser.add_argument("--out", default="eval/RESULTS.md")
    eval_parser.add_argument("--yes", action="store_true", help="Skip the cost confirmation prompt.")
    eval_parser.set_defaults(func=cmd_eval)

    site_parser = subparsers.add_parser(
        "site", help="Build one self-contained HTML report from a directory of JSON reports. No API calls."
    )
    site_parser.add_argument("report_dir", help="Directory of per-page JSON reports (from check/batch --out).")
    site_parser.add_argument("--out", default="docs/index.html")
    site_parser.add_argument("--labels", default="eval/labels.csv", help="Hand labels to show beside each page's type.")
    site_parser.add_argument("--eval", default="eval/RESULTS.md", help="Page-type eval results to include.")
    site_parser.add_argument("--repo-url", default=None, help="Link to the source repository, shown in the report.")
    site_parser.set_defaults(func=cmd_site)

    return parser


def main(argv: list[str] | None = None) -> int:
    # Reports quote page text, which can hold characters a Windows console
    # code page can't encode; replace those rather than crash mid-report.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
