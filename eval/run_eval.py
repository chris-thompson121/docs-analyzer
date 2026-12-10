#!/usr/bin/env python
"""Standalone entry point for the evaluation harness.

Usage:
    python eval/run_eval.py --labels eval/labels.csv --models haiku,sonnet

Calls the real Claude API -- this is the one script in the project that
does, by design (see the project's cost-confirmation policy, enforced
below via confirm_batch_run). A thin wrapper over
docs_quality_analyzer.evaluation; `docs-quality-analyzer eval` calls the
exact same functions, so the two entry points can never disagree on a
number.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from docs_quality_analyzer.client_factory import build_client  # noqa: E402
from docs_quality_analyzer.confirmation import confirm_batch_run  # noqa: E402
from docs_quality_analyzer.config import PROJECT_ROOT, get_model_pricing, resolve_model  # noqa: E402
from docs_quality_analyzer.evaluation import (  # noqa: E402
    compute_metrics,
    estimate_eval_cost,
    evaluate_model,
    load_labels,
    render_results_markdown,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", default="eval/labels.csv")
    parser.add_argument("--models", default="haiku", help="Comma-separated short names or full model IDs.")
    parser.add_argument("--out", default="eval/RESULTS.md")
    parser.add_argument("--yes", action="store_true", help="Skip the cost confirmation prompt.")
    args = parser.parse_args(argv)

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
        results = evaluate_model(client, labels, model, pricing_by_model[model])
        all_results[model] = results
        metrics = compute_metrics(model, results)
        metrics_by_model[model] = metrics
        print(f"{model}: accuracy={metrics.accuracy:.1%} cost=${metrics.total_cost_usd:.4f}")

    out_path = PROJECT_ROOT / args.out if not Path(args.out).is_absolute() else Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_results_markdown(all_results, metrics_by_model), encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
