"""Runs the classify step against hand-labeled pages and scores it.

Scoped to the classify step only (page_type, confidence, is_mixed_type):
that's what eval/labels.csv records a human judgment for. Running the
check step too would roughly double eval cost without producing any
metric this module reports. See eval/run_eval.py for the CLI entry
point, and eval/RESULTS.md for numbers from a real run -- nothing here
fabricates results; it only produces the machinery to measure them.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from docs_quality_analyzer.config import ModelPricing
from docs_quality_analyzer.cost import compute_requests_cost, estimate_request_cost, estimate_tokens_from_text
from docs_quality_analyzer.estimate import ASSUMED_CLASSIFY_OUTPUT_TOKENS, _CLASSIFY_SYSTEM_TOKENS
from docs_quality_analyzer.llm_client import classify_page
from docs_quality_analyzer.models import PageType

ALL_PAGE_TYPES = [t.value for t in PageType]


@dataclass
class LabelRow:
    path: str  # relative to a root directory, normally the project root
    human_type: str
    human_mixed: bool


def load_labels(csv_path: Path) -> list[LabelRow]:
    rows = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for record in csv.DictReader(f):
            rows.append(
                LabelRow(
                    path=record["path"].strip(),
                    human_type=record["human_type"].strip(),
                    human_mixed=record["human_mixed"].strip().lower() == "true",
                )
            )
    return rows


@dataclass
class PageEvalResult:
    path: str
    human_type: str
    human_mixed: bool
    predicted_type: Optional[str]
    predicted_confidence: Optional[float]
    predicted_mixed: Optional[bool]
    input_tokens: int
    output_tokens: int
    cache_read_input_tokens: int
    latency_seconds: float
    validation_failed: bool
    cost_usd: float

    @property
    def type_correct(self) -> bool:
        return self.predicted_type == self.human_type

    @property
    def is_cache_hit(self) -> bool:
        return self.cache_read_input_tokens > 0


def evaluate_model(
    client: Any,
    labels: list[LabelRow],
    model: str,
    pricing: ModelPricing,
    root: Optional[Path] = None,
) -> list[PageEvalResult]:
    """Classify every labeled page once with `model` and score each call.

    `root` defaults to the current working directory -- label paths in
    labels.csv are relative to wherever the CLI is run, matching how
    `check`/`batch`/`estimate` already treat their path arguments.
    """
    base = root if root is not None else Path(".")
    results = []
    for label in labels:
        text = (base / label.path).read_text(encoding="utf-8")
        call = classify_page(client, text, model)
        parsed = call.parsed
        results.append(
            PageEvalResult(
                path=label.path,
                human_type=label.human_type,
                human_mixed=label.human_mixed,
                predicted_type=parsed.page_type.value if parsed else None,
                predicted_confidence=parsed.confidence if parsed else None,
                predicted_mixed=parsed.is_mixed_type if parsed else None,
                input_tokens=call.usage.input_tokens,
                output_tokens=call.usage.output_tokens,
                cache_read_input_tokens=call.usage.cache_read_input_tokens,
                latency_seconds=call.latency_seconds,
                validation_failed=call.validation_failed,
                cost_usd=compute_requests_cost(call.usages_to_price, pricing),
            )
        )
    return results


@dataclass
class ModelMetrics:
    model: str
    page_count: int
    accuracy: float
    confusion_matrix: dict[tuple[str, str], int]
    mixed_precision: Optional[float]
    mixed_recall: Optional[float]
    avg_latency_seconds: float
    total_cost_usd: float
    avg_cost_usd: float
    cache_hit_rate: float
    validation_failure_count: int


def compute_metrics(model: str, results: list[PageEvalResult]) -> ModelMetrics:
    n = len(results)
    valid = [r for r in results if not r.validation_failed]

    correct = sum(1 for r in valid if r.type_correct)
    accuracy = correct / n if n else 0.0

    confusion: dict[tuple[str, str], int] = {}
    for r in valid:
        key = (r.human_type, r.predicted_type or "none")
        confusion[key] = confusion.get(key, 0) + 1

    true_positive = sum(1 for r in valid if r.human_mixed and r.predicted_mixed)
    false_positive = sum(1 for r in valid if not r.human_mixed and r.predicted_mixed)
    false_negative = sum(1 for r in valid if r.human_mixed and not r.predicted_mixed)
    mixed_precision = (
        true_positive / (true_positive + false_positive) if (true_positive + false_positive) else None
    )
    mixed_recall = (
        true_positive / (true_positive + false_negative) if (true_positive + false_negative) else None
    )

    return ModelMetrics(
        model=model,
        page_count=n,
        accuracy=accuracy,
        confusion_matrix=confusion,
        mixed_precision=mixed_precision,
        mixed_recall=mixed_recall,
        avg_latency_seconds=(sum(r.latency_seconds for r in results) / n) if n else 0.0,
        total_cost_usd=sum(r.cost_usd for r in results),
        avg_cost_usd=(sum(r.cost_usd for r in results) / n) if n else 0.0,
        cache_hit_rate=(sum(1 for r in results if r.is_cache_hit) / n) if n else 0.0,
        validation_failure_count=sum(1 for r in results if r.validation_failed),
    )


def estimate_eval_cost(
    labels: list[LabelRow],
    models: list[str],
    pricing_by_model: dict[str, ModelPricing],
    root: Optional[Path] = None,
) -> float:
    """No-network estimate for the whole eval run: len(labels) x len(models) calls."""
    base = root if root is not None else Path(".")
    total = 0.0
    for label in labels:
        page_tokens = estimate_tokens_from_text((base / label.path).read_text(encoding="utf-8"))
        input_tokens = _CLASSIFY_SYSTEM_TOKENS + page_tokens
        for model in models:
            total += estimate_request_cost(input_tokens, ASSUMED_CLASSIFY_OUTPUT_TOKENS, pricing_by_model[model])
    return total


def find_disagreements(all_results: dict[str, list[PageEvalResult]]) -> list[dict]:
    """Pages where a model disagreed with the human label or with another model."""
    by_path: dict[str, dict[str, PageEvalResult]] = {}
    for model, results in all_results.items():
        for r in results:
            by_path.setdefault(r.path, {})[model] = r

    disagreements = []
    for path, per_model in sorted(by_path.items()):
        sample = next(iter(per_model.values()))
        all_types = {r.predicted_type for r in per_model.values()} | {sample.human_type}
        all_mixed = {r.predicted_mixed for r in per_model.values()} | {sample.human_mixed}
        if len(all_types) > 1 or len(all_mixed) > 1:
            disagreements.append(
                {
                    "path": path,
                    "human_type": sample.human_type,
                    "human_mixed": sample.human_mixed,
                    "predictions": {m: (r.predicted_type, r.predicted_mixed) for m, r in per_model.items()},
                }
            )
    return disagreements


def render_results_markdown(
    all_results: dict[str, list[PageEvalResult]],
    metrics_by_model: dict[str, ModelMetrics],
) -> str:
    lines = [
        "# Evaluation results",
        "",
        "Run against the hand-labeled pages in eval/labels.csv. Every "
        "number below comes from a real API run (see eval/run_eval.py), "
        "not an estimate.",
        "",
    ]

    for model, metrics in metrics_by_model.items():
        lines.append(f"## {model}")
        lines.append(f"- Pages evaluated: {metrics.page_count}")
        lines.append(f"- Classification accuracy: {metrics.accuracy:.1%}")
        lines.append(
            f"- Mixed-type precision: {metrics.mixed_precision:.1%}"
            if metrics.mixed_precision is not None
            else "- Mixed-type precision: n/a (model never predicted mixed)"
        )
        lines.append(
            f"- Mixed-type recall: {metrics.mixed_recall:.1%}"
            if metrics.mixed_recall is not None
            else "- Mixed-type recall: n/a (no pages labeled mixed)"
        )
        lines.append(f"- Average latency: {metrics.avg_latency_seconds:.2f}s")
        lines.append(f"- Total cost: ${metrics.total_cost_usd:.4f}")
        lines.append(f"- Average cost per page: ${metrics.avg_cost_usd:.5f}")
        lines.append(f"- Cache hit rate: {metrics.cache_hit_rate:.1%}")
        if metrics.validation_failure_count:
            lines.append(f"- Validation failures (after retry): {metrics.validation_failure_count}")
        lines.append("")
        lines.append("### Confusion matrix (rows: human label, columns: predicted)")
        lines.append("")
        columns = ALL_PAGE_TYPES + ["none"]
        lines.append("| | " + " | ".join(columns) + " |")
        lines.append("|---" * (len(columns) + 1) + "|")
        for human in ALL_PAGE_TYPES:
            row = [str(metrics.confusion_matrix.get((human, pred), 0)) for pred in columns]
            lines.append(f"| **{human}** | " + " | ".join(row) + " |")
        lines.append("")

    disagreements = find_disagreements(all_results)
    lines.append("## Disagreements")
    lines.append("")
    if not disagreements:
        lines.append("None -- every model agreed with the human label and with each other.")
    else:
        lines.append(
            "Pages where a model disagreed with the human label or with "
            "another model. Review these by hand -- they're the cases "
            "where the model's judgment and a human's diverge."
        )
        lines.append("")
        model_names = list(metrics_by_model.keys())
        lines.append("| path | human | " + " | ".join(model_names) + " |")
        lines.append("|---" * (2 + len(model_names)) + "|")
        for d in disagreements:
            human_label = f"{d['human_type']}{' (mixed)' if d['human_mixed'] else ''}"
            cells = []
            for name in model_names:
                prediction = d["predictions"].get(name)
                if prediction is None:
                    cells.append("n/a")
                else:
                    pred_type, pred_mixed = prediction
                    cells.append(f"{pred_type or 'none'}{' (mixed)' if pred_mixed else ''}")
            lines.append(f"| {d['path']} | {human_label} | " + " | ".join(cells) + " |")
    lines.append("")

    return "\n".join(lines)
