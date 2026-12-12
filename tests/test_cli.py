"""Tests for the CLI: argument parsing, the batch confirmation gate, and
the check/batch commands end-to-end against a fake Anthropic client.
No network access.
"""

import json
from pathlib import Path

import pytest

from docs_quality_analyzer import cli
from tests.fakes import FakeAnthropicClient, FakeMessage, FakeJsonBlock, FakeUsage, fake_aeo_ratings


def _classify_block(page_type="how-to"):
    return FakeJsonBlock(input={"page_type": page_type, "confidence": 0.9, "is_mixed_type": False, "mixed_type_sections": []},
    )


def _check_block(findings=None):
    return FakeJsonBlock(input={"findings": findings or []})


def _two_call_responses():
    return [
        FakeMessage(content=[_classify_block()], usage=FakeUsage()),
        FakeMessage(content=[_check_block()], usage=FakeUsage()),
        FakeMessage(content=[FakeJsonBlock(fake_aeo_ratings())], usage=FakeUsage()),
    ]


# --- confirm_batch_run -------------------------------------------------


def test_confirm_batch_run_small_batch_never_prompts():
    def fail_if_called(_prompt):
        raise AssertionError("input() should not be called for a small batch")

    assert cli.confirm_batch_run(5, estimated_cost_usd=1.0, auto_yes=False, input_func=fail_if_called) is True


def test_confirm_batch_run_large_batch_without_yes_prompts_and_honors_answer():
    assert cli.confirm_batch_run(6, 1.0, auto_yes=False, input_func=lambda _p: "y") is True
    assert cli.confirm_batch_run(6, 1.0, auto_yes=False, input_func=lambda _p: "n") is False
    assert cli.confirm_batch_run(6, 1.0, auto_yes=False, input_func=lambda _p: "") is False


def test_confirm_batch_run_auto_yes_skips_prompt_for_large_batch():
    def fail_if_called(_prompt):
        raise AssertionError("input() should not be called when --yes is passed")

    assert cli.confirm_batch_run(100, 50.0, auto_yes=True, input_func=fail_if_called) is True


# --- cmd_check ----------------------------------------------------------


def test_cmd_check_writes_report_to_out_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    page = tmp_path / "example.md"
    page.write_text("# How to do a thing\n\n1. Do it.\n")
    out_dir = tmp_path / "out"

    monkeypatch.setattr(cli, "build_client", lambda: FakeAnthropicClient(_two_call_responses()))

    exit_code = cli.main(["check", str(page), "--model", "haiku", "--out", str(out_dir)])

    assert exit_code == 0
    assert (out_dir / "example.json").exists()
    assert (out_dir / "example.md").exists()
    data = json.loads((out_dir / "example.json").read_text())
    assert data["page_type"] == "how-to"


def test_cmd_check_missing_file_returns_error_without_building_a_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def fail_if_called():
        raise AssertionError("build_client should not be called for a missing file")

    monkeypatch.setattr(cli, "build_client", fail_if_called)

    exit_code = cli.main(["check", str(tmp_path / "missing.md")])

    assert exit_code == 1


# --- cmd_batch ------------------------------------------------------------


def test_cmd_batch_over_threshold_without_yes_aborts_before_any_api_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    for i in range(6):
        (tmp_path / f"page{i}.md").write_text(f"# Page {i}\n\nSome body text.\n")

    def fail_if_called():
        raise AssertionError("build_client should not be called when the user declines")

    monkeypatch.setattr(cli, "build_client", fail_if_called)
    monkeypatch.setattr(cli, "confirm_batch_run", lambda *a, **k: False)

    exit_code = cli.main(["batch", str(tmp_path), "--out", str(tmp_path / "out")])

    assert exit_code == 1
    assert not (tmp_path / "out").exists()


def test_cmd_batch_at_or_below_threshold_runs_without_prompting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    for i in range(3):
        (tmp_path / f"page{i}.md").write_text(f"# Page {i}\n\nSome body text.\n")
    out_dir = tmp_path / "out"

    responses = []
    for _ in range(3):
        responses.extend(_two_call_responses())
    monkeypatch.setattr(cli, "build_client", lambda: FakeAnthropicClient(responses))

    exit_code = cli.main(["batch", str(tmp_path), "--out", str(out_dir)])

    assert exit_code == 0
    assert len(list(out_dir.glob("*.md"))) == 3
    assert len(list(out_dir.glob("*.json"))) == 3


def test_cmd_batch_no_markdown_files_returns_zero_without_building_a_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def fail_if_called():
        raise AssertionError("build_client should not be called when there are no pages")

    monkeypatch.setattr(cli, "build_client", fail_if_called)

    exit_code = cli.main(["batch", str(tmp_path)])

    assert exit_code == 0


# --- cmd_estimate: must never touch the API -------------------------------


def test_cmd_estimate_never_builds_a_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    (tmp_path / "page.md").write_text("# Page\n\nSome body text.\n")

    def fail_if_called():
        raise AssertionError("estimate must never call build_client")

    monkeypatch.setattr(cli, "build_client", fail_if_called)

    exit_code = cli.main(["estimate", str(tmp_path)])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "Estimated cost" in output


# --- argument parsing -------------------------------------------------------


def test_build_parser_defaults():
    parser = cli.build_parser()
    args = parser.parse_args(["check", "page.md"])
    assert args.model == "haiku"
    assert args.format == "md"
    assert args.out is None


def test_build_parser_requires_a_command():
    parser = cli.build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])


# --- cmd_eval ---------------------------------------------------------


def test_cmd_eval_writes_results_and_respects_cwd_relative_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    (tmp_path / "a.md").write_text("# A tutorial\n\n1. Do it.\n")
    (tmp_path / "labels.csv").write_text("path,human_type,human_mixed\na.md,tutorial,false\n")
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(cli, "build_client", lambda: FakeAnthropicClient([FakeMessage(content=[_classify_block("tutorial")], usage=FakeUsage())]))

    exit_code = cli.main(["eval", "--labels", "labels.csv", "--out", "RESULTS.md"])

    assert exit_code == 0
    results_text = (tmp_path / "RESULTS.md").read_text()
    assert "100.0%" in results_text  # one page, correctly classified


def test_cmd_eval_over_threshold_without_yes_aborts_before_any_api_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    rows = ["path,human_type,human_mixed"]
    for i in range(6):
        (tmp_path / f"p{i}.md").write_text(f"# Page {i}\n\nBody.\n")
        rows.append(f"p{i}.md,tutorial,false")
    (tmp_path / "labels.csv").write_text("\n".join(rows) + "\n")
    monkeypatch.chdir(tmp_path)

    def fail_if_called():
        raise AssertionError("build_client should not be called when the user declines")

    monkeypatch.setattr(cli, "build_client", fail_if_called)
    monkeypatch.setattr(cli, "confirm_batch_run", lambda *a, **k: False)

    exit_code = cli.main(["eval", "--labels", "labels.csv"])

    assert exit_code == 1
    assert not (tmp_path / "eval" / "RESULTS.md").exists()


def test_eval_labels_csv_paths_all_resolve():
    """Sanity check on the real eval/labels.csv shipped with the project.

    Synthetic pages are committed, so they must exist. Public pages are
    gitignored (they're other publishers' content) and fetched by
    scripts/fetch_public_samples.py, so each must be listed in sources.csv.
    """
    import csv

    from docs_quality_analyzer.config import PROJECT_ROOT
    from docs_quality_analyzer.evaluation import load_labels

    labels = load_labels(PROJECT_ROOT / "eval" / "labels.csv")
    with open(PROJECT_ROOT / "samples" / "public" / "sources.csv", encoding="utf-8") as f:
        fetchable = {f"samples/public/{row['file']}" for row in csv.DictReader(f)}

    assert sum(label.path.startswith("samples/synthetic/") for label in labels) == 16
    for label in labels:
        if label.path.startswith("samples/public/"):
            assert label.path in fetchable, f"not in sources.csv: {label.path}"
        else:
            assert (PROJECT_ROOT / label.path).is_file(), f"missing sample: {label.path}"
