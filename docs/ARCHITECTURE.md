# Architecture

One section per module: what it's for, and the design decision in it that isn't obvious from the code alone.

## `config.py`

**Role:** Loads `ANTHROPIC_API_KEY` (env var or `.env`), maps short model names to full IDs via `config/models.yaml`, loads per-model pricing from `config/pricing.yaml`.

**Key decision:** A missing API key calls `sys.exit()` with a plain-language message instead of letting an exception propagate. A missing key is a setup problem for whoever is running the CLI, not a bug in the program -- they shouldn't have to read a traceback to fix it.

## `models.py`

**Role:** The Pydantic schemas every pipeline stage produces or consumes: `Finding`, `Severity`, `PageType`, `ClassifyResult`, `CheckResult`, `MixedTypeSection`.

**Key decision:** One `Finding` schema is shared by deterministic checks (Step 0) and the LLM check step (Step 2). Defining it once, rather than per-source, is what lets `report.py` treat a rule-sourced finding and a model-sourced finding identically -- there's no conversion step, and no risk of the two drifting apart in shape.

## `checks_deterministic.py`

**Role:** Step 0 -- heading structure, code-fence language tags, long sentences, bare link text, and a multi-action-step heuristic. Pure regex/line-based parsing, no network access.

**Key decision:** A single fence mask (`_compute_fence_mask`) is computed once per page and shared by every check, instead of each check re-deriving "am I inside a code block" independently. Beyond avoiding duplicated logic, this fixes a real bug class: without it, a shell comment (`# do this`) or a numbered step inside an example code block gets misread as a real heading or a real documentation step.

## `rules_loader.py` / `prompts.py`

**Role:** `rules_loader.py` loads `rules/diataxis.yaml` and `rules/style.yaml` and renders them to prompt text. `prompts.py` combines that rendered text with fixed instructions to build the classify and check system prompts.

**Key decision:** The check step's prompt renders only the detected type's Diátaxis section (`render_diataxis_section(rules, page_type)`), not all four. A tutorial is checked against tutorial rules only -- it's never told it's missing a parameter reference table, because that's not what a tutorial is for.

## `schemas.py`

**Role:** Hand-written JSON schemas (`CLASSIFY_SCHEMA`, `CHECK_SCHEMA`) sent as structured outputs in `output_config.format`. Structured outputs accept only a subset of JSON Schema (no `minimum`/`maximum`), so ranges are stated in descriptions and enforced by Pydantic.

**Key decision:** Written by hand rather than generated from the Pydantic models via `.model_json_schema()`. Generating it would save a few lines, but would also hand Claude Pydantic's `$defs`/`$ref` structure and auto-generated titles instead of descriptions written for Claude to read. For two schemas, writing them directly is clearer than making the schema a generated artifact of a model it needs to stay in lockstep with anyway.

## `usage.py`

**Role:** `TokenUsage`, a four-field dataclass (input/output/cache-write/cache-read tokens) built from an API response's `usage` object.

**Key decision:** Deliberately not the SDK's own `Usage` type. `cost.py` and `report.py` depend on this small struct instead of the SDK's response shape, so an SDK upgrade that changes `Usage`'s fields can't silently break cost reporting, and tests can construct usage values without building a fake SDK object that matches its exact field set.

## `llm_client.py`

**Role:** `classify_page()` and `check_page()` -- the two structured-output calls to Claude, with Pydantic validation and a one-retry policy on validation failure.

**Key decision:** Structured outputs, not forced tool use. The first version forced a tool call with `tool_choice`; Claude Sonnet 5.5 and Opus 5.5 reject that with a 400 error, and Anthropic's docs name structured outputs as the replacement (they work on every model). Structured outputs guarantee the response is *shaped* like the schema; they don't guarantee the values make sense (a confidence of 7, which the schema can't rule out). Pydantic validation is a second, independent line of defense for that, and it also lowercases enum values, since structured outputs don't guarantee their capitalization. On failure, the validation error is sent back to Claude in a follow-up message and the call is retried exactly once (except after a refusal or a response cut off at `max_tokens`, where a retry wouldn't help); a second failure is recorded on the result (`validation_failed=True`), never raised, so one bad page can't take down a batch run.

## `cost.py`

**Role:** `compute_actual_cost()` turns real `TokenUsage` into a USD figure using `config/pricing.yaml`. `estimate_tokens_from_text()` / `estimate_request_cost()` approximate cost from word counts alone, with no network call, for the `estimate` command and the confirmation gate.

**Key decision:** Claude Haiku 5.5 bills a request at a higher rate in full once its *total* prompt (cache reads + cache writes + uncached input) crosses 100,000 tokens -- not just the tokens past the threshold. `compute_actual_cost` implements that exact rule rather than a simpler per-tier blend, because the simpler version would quietly under- or over-report cost near the boundary.

## `report.py`

**Role:** `PageReport` -- the per-page result combining Step 0/1/2 output -- plus `to_json_dict()` and `render_markdown()`.

**Key decision:** `PageReport` is a plain dataclass, not a Pydantic model, unlike `Finding`/`ClassifyResult`/`CheckResult`. Those three validate untrusted LLM output at a boundary; `PageReport` is assembled entirely from data this codebase already validated. Reaching for Pydantic there would add runtime validation cost and ceremony for no safety benefit.

## `aeo.py`

**Role:** The AEO score. Measures the rules `rules/aeo.yaml` marks `judged_by: code` (gerund headings, emphasis, paragraph length), merges them with Claude's ratings for the `judged_by: claude` rules, checks each Claude quote against the page (`evidence_is_on_page`), and computes the score.

**Key decision:** The score is built from per-rule ratings on a three-level scale, not asked of Claude as a number. A model-generated "73%" can't be checked and moves between runs; a rating with a quoted reason can be checked, and the score derived from those ratings is reproducible arithmetic. The Claude schema (`schemas.build_aeo_schema`) is generated from the rules file with one *required* property per rule, so the API guarantees every rule gets rated, and each rating lists evidence and explanation before the rating itself, so Claude quotes before it decides.

## `site.py` and `templates/report.html`

**Role:** `docs-quality-analyzer site` -- turns a directory of per-page JSON reports, plus `rules/aeo.yaml`, `eval/labels.csv`, and `eval/RESULTS.md`, into one self-contained HTML file: styles, script, and data inline, no network requests. It opens the same from disk, as a download, or on GitHub Pages (published from `docs/`).

**Key decision:** One file rather than a site of linked pages, so it can be emailed, downloaded, or attached and still work. Report text (Claude output and quotes from third-party pages) is embedded as JSON and only ever inserted with `textContent`, never as HTML; the embedded JSON escapes `</` so no string can close the script element early. Colors follow the data-viz method: ratings use blue / amber / red rather than green / amber / red, because green vs red fails a deuteranopia separation check, and every rating also carries an icon and label.

## `pipeline.py`

**Role:** `process_page()` -- runs Steps 0 to 3 for one page and builds its report. `discover_markdown_files()` finds `.md` files under a directory.

**Key decision:** This is the *only* code path that runs a page through the pipeline. `check` and `batch` both call it, so a page checked individually behaves identically to the same page checked as part of a batch -- there's no second implementation to drift out of sync.

## `estimate.py`

**Role:** `estimate_batch_cost()` -- a no-network cost estimate for a list of pages, shared by the `estimate` command and `batch`'s confirmation gate.

**Key decision:** Being shared is the point: `estimate` and `batch`'s "here's what this will cost" prompt must report the same number for the same pages, or the estimate command would be lying about what `batch` is actually about to do.

## `confirmation.py`

**Role:** `confirm_batch_run()` -- the single definition of "this run is big enough to ask about."

**Key decision:** Originally lived inside `cli.py`; pulled out once `eval` needed the identical gate (page count x model count) as `batch`. One function means `batch` and `eval` can never define "more than 5" differently by accident.

## `evaluation.py`

**Role:** Runs the classify step against hand-labeled pages (`eval/labels.csv`) and scores it: accuracy, confusion matrix, mixed-type precision/recall, latency, cost, cache hit rate, and cross-model/cross-human disagreements.

**Key decision:** Scores the classify step only, not the check step. `labels.csv` records a human judgment of page type and mixed-type status -- that's what there's ground truth for. Running the check step through eval too would roughly double its cost without producing a single metric this module could report, since there's no labeled "correct findings" dataset to compare against.

## `client_factory.py`

**Role:** `build_client()` -- the only place `anthropic.Anthropic()` gets constructed.

**Key decision:** Isolating it here means `cli.py`'s tests never import the real SDK client; they monkeypatch this one function and inject `tests/fakes.FakeAnthropicClient` instead.

## `cli.py`

**Role:** The `check` / `batch` / `estimate` / `eval` subcommands, and the one place typed `anthropic` exceptions get caught and turned into a one-line message.

**Key decision:** Error handling lives at this boundary only. Nothing deeper in the pipeline (`llm_client.py`, `pipeline.py`, `evaluation.py`) catches or interprets an `AuthenticationError` or `RateLimitError` -- they let it propagate, so there's exactly one place that knows what an API error looks like to a user.

## `tests/fakes.py`

**Role:** `FakeAnthropicClient` -- a minimal stand-in implementing only `client.messages.create(...)`, returning pre-scripted responses in order.

**Key decision:** Not a mocking-library mock. A plain class with a `.calls` list and a queue of canned `FakeMessage` objects is enough to drive every code path (including the validation-retry path, by scripting "bad response, then good response") and makes the request a test is asserting on (`client.messages.calls[0]["output_config"]`, for instance) trivial to inspect.
