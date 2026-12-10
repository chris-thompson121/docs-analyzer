"""Tests for the evaluation harness's scoring logic. No network access --
drives evaluate_model against FakeAnthropicClient over temp files, never
the real samples (keeps these tests independent of sample content).
"""

from pathlib import Path

from docs_quality_analyzer.config import get_model_pricing
from docs_quality_analyzer.evaluation import (
    LabelRow,
    compute_metrics,
    estimate_eval_cost,
    evaluate_model,
    find_disagreements,
    load_labels,
    render_results_markdown,
)
from tests.fakes import FakeAnthropicClient, FakeMessage, FakeToolUseBlock, FakeUsage

PRICING = get_model_pricing("claude-haiku-5-5")


def _classify_block(page_type: str, is_mixed: bool = False) -> FakeToolUseBlock:
    return FakeToolUseBlock(
        name="classify_page",
        input={"page_type": page_type, "confidence": 0.9, "is_mixed_type": is_mixed, "mixed_type_sections": []},
    )


def test_load_labels_parses_csv(tmp_path: Path):
    csv_path = tmp_path / "labels.csv"
    csv_path.write_text("path,human_type,human_mixed\na.md,tutorial,false\nb.md,reference,true\n")

    labels = load_labels(csv_path)

    assert labels == [
        LabelRow(path="a.md", human_type="tutorial", human_mixed=False),
        LabelRow(path="b.md", human_type="reference", human_mixed=True),
    ]


def _write_pages(tmp_path: Path, names: list[str]) -> list[LabelRow]:
    labels = []
    for name, human_type in names:
        (tmp_path / name).write_text(f"# {name}\n\nSome body text about {name}.\n")
        labels.append(LabelRow(path=name, human_type=human_type, human_mixed=False))
    return labels


def test_evaluate_model_scores_correct_and_incorrect_predictions(tmp_path: Path):
    labels = _write_pages(tmp_path, [("a.md", "tutorial"), ("b.md", "reference")])
    client = FakeAnthropicClient(
        [
            FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage()),  # correct
            FakeMessage(content=[_classify_block("how-to")], usage=FakeUsage()),  # wrong (human said reference)
        ]
    )

    results = evaluate_model(client, labels, "claude-haiku-5-5", PRICING, root=tmp_path)

    assert results[0].type_correct is True
    assert results[1].type_correct is False


def test_compute_metrics_accuracy_and_confusion_matrix(tmp_path: Path):
    labels = _write_pages(tmp_path, [("a.md", "tutorial"), ("b.md", "reference"), ("c.md", "tutorial")])
    client = FakeAnthropicClient(
        [
            FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage()),
            FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage()),  # wrong
            FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage()),
        ]
    )
    results = evaluate_model(client, labels, "claude-haiku-5-5", PRICING, root=tmp_path)

    metrics = compute_metrics("claude-haiku-5-5", results)

    assert metrics.page_count == 3
    assert metrics.accuracy == 2 / 3
    assert metrics.confusion_matrix[("tutorial", "tutorial")] == 2
    assert metrics.confusion_matrix[("reference", "tutorial")] == 1


def test_compute_metrics_mixed_precision_and_recall(tmp_path: Path):
    labels = [
        LabelRow(path="a.md", human_type="tutorial", human_mixed=True),
        LabelRow(path="b.md", human_type="tutorial", human_mixed=False),
        LabelRow(path="c.md", human_type="tutorial", human_mixed=True),
    ]
    for label in labels:
        (tmp_path / label.path).write_text("# Page\n\nBody.\n")

    client = FakeAnthropicClient(
        [
            FakeMessage(content=[_classify_block("tutorial", is_mixed=True)], usage=FakeUsage()),  # TP
            FakeMessage(content=[_classify_block("tutorial", is_mixed=True)], usage=FakeUsage()),  # FP
            FakeMessage(content=[_classify_block("tutorial", is_mixed=False)], usage=FakeUsage()),  # FN
        ]
    )
    results = evaluate_model(client, labels, "claude-haiku-5-5", PRICING, root=tmp_path)
    metrics = compute_metrics("claude-haiku-5-5", results)

    assert metrics.mixed_precision == 1 / 2  # 1 TP, 1 FP
    assert metrics.mixed_recall == 1 / 2  # 1 TP, 1 FN


def test_compute_metrics_handles_no_pages_without_dividing_by_zero():
    metrics = compute_metrics("claude-haiku-5-5", [])
    assert metrics.accuracy == 0.0
    assert metrics.cache_hit_rate == 0.0


def test_find_disagreements_flags_pages_where_models_or_human_differ(tmp_path: Path):
    labels = _write_pages(tmp_path, [("a.md", "tutorial"), ("b.md", "reference")])

    haiku_client = FakeAnthropicClient(
        [
            FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage()),  # agrees
            FakeMessage(content=[_classify_block("how-to")], usage=FakeUsage()),  # disagrees with human
        ]
    )
    sonnet_client = FakeAnthropicClient(
        [
            FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage()),  # agrees
            FakeMessage(content=[_classify_block("reference")], usage=FakeUsage()),  # agrees with human
        ]
    )
    haiku_results = evaluate_model(haiku_client, labels, "claude-haiku-5-5", PRICING, root=tmp_path)
    sonnet_results = evaluate_model(sonnet_client, labels, "claude-sonnet-5-5", PRICING, root=tmp_path)

    disagreements = find_disagreements(
        {"claude-haiku-5-5": haiku_results, "claude-sonnet-5-5": sonnet_results}
    )

    assert len(disagreements) == 1
    assert disagreements[0]["path"] == "b.md"


def test_render_results_markdown_includes_accuracy_and_disagreements(tmp_path: Path):
    labels = _write_pages(tmp_path, [("a.md", "tutorial")])
    client = FakeAnthropicClient([FakeMessage(content=[_classify_block("how-to")], usage=FakeUsage())])
    results = evaluate_model(client, labels, "claude-haiku-5-5", PRICING, root=tmp_path)
    metrics = compute_metrics("claude-haiku-5-5", results)

    markdown = render_results_markdown({"claude-haiku-5-5": results}, {"claude-haiku-5-5": metrics})

    assert "claude-haiku-5-5" in markdown
    assert "Classification accuracy" in markdown
    assert "a.md" in markdown  # disagreement: human said tutorial, model said how-to


def test_estimate_eval_cost_scales_with_pages_times_models(tmp_path: Path):
    labels = _write_pages(tmp_path, [("a.md", "tutorial"), ("b.md", "reference")])
    pricing_by_model = {"claude-haiku-5-5": PRICING, "claude-sonnet-5-5": get_model_pricing("claude-sonnet-5-5")}

    one_model_cost = estimate_eval_cost(labels, ["claude-haiku-5-5"], pricing_by_model, root=tmp_path)
    two_model_cost = estimate_eval_cost(
        labels, ["claude-haiku-5-5", "claude-sonnet-5-5"], pricing_by_model, root=tmp_path
    )

    assert two_model_cost > one_model_cost
