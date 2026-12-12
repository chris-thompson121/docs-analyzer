# Docs Quality Analyzer

A command-line tool that checks Markdown documentation pages against the [Diátaxis](https://diataxis.fr) framework, a style guide, and answer engine optimization (AEO) guidelines, using the Claude API.

**[View the report for 21 real documentation pages](https://chris-thompson121.github.io/docs-analyzer/)**: scores, a page-by-rule grid, and every page's findings and evidence. It's one self-contained file ([`docs/index.html`](docs/index.html)), so you can also download it and open it offline.

## The problem

Doc teams get told to "run it through an LLM" for review, but that usually means an opaque chat conversation: no visibility into what it cost, no structured output you can diff or track over time, and no way to see which rules it was actually checking against. This project is the opposite of that on purpose. Every rule lives in a plain YAML file you can read and edit. Every API call's token usage, cache behavior, and cost is reported, never estimated after the fact. Every finding is a structured record (`rule_id`, `severity`, `location`, `excerpt`, `explanation`, `suggested_fix`), not a paragraph of prose.

## Approach

Each page goes through four steps:

- **Step 0 -- deterministic checks.** Word count, heading structure, code blocks missing a language tag, empty headings, long sentences, vague link text, and a heuristic for multi-action numbered steps. No API call. See [Why deterministic checks don't need a model](#why-deterministic-checks-dont-need-a-model) below.
- **Step 1 -- classify.** Claude classifies the page as one of the four Diátaxis types (tutorial, how-to, reference, explanation), with a confidence score, and flags sections that read as a different type than the page overall.
- **Step 2 -- check.** Claude evaluates the page against the detected type's rules and a style guide, scoped to just that type (a tutorial is never checked against reference rules).
- **Step 3 -- AEO score.** The page is scored against answer engine optimization rules: how well people and AI search tools can find, understand, and cite it. See [AEO score](#aeo-score) below. Skip it with `--no-aeo`.

All three LLM steps use structured outputs (a JSON schema in `output_config.format`) rather than parsing free-form text, validate the result with Pydantic, and retry exactly once if validation fails -- feeding the validation error back to Claude as the retry prompt. (An earlier version forced a tool call via `tool_choice`; Claude Sonnet 5.5 and Opus 5.5 reject that with a 400 error, which the first real eval run surfaced.) A second failure is recorded, not raised; one bad page shouldn't stop a batch run.

## Architecture

```
                              ┌────────────────────────┐
                              │   cli.py                │
                              │   check / batch /       │
                              │   estimate / eval       │
                              └────────────┬─────────────┘
                                           │
                  ┌─────────────────────────┼──────────────────────────┐
                  ▼                         ▼                          ▼
        ┌──────────────────┐      ┌──────────────────┐      ┌──────────────────────┐
        │  estimate.py       │      │  pipeline.py       │      │  evaluation.py          │
        │  word-count cost   │      │  process_page():   │      │  classify-only scoring  │
        │  estimate, no       │      │  one page, Steps   │      │  against eval/labels.csv│
        │  network call       │      │  0 -> 1 -> 2        │      │                          │
        └──────────────────┘      └─────────┬─────────┘      └────────────┬─────────────┘
                                             │                              │
                 ┌────────────────────────────┼──────────────────────────────┘
                 ▼                            ▼
     ┌────────────────────────┐   ┌─────────────────────────────┐
     │ checks_deterministic.py │   │ llm_client.py                 │
     │ Step 0: regex/heading    │   │ classify_page() / check_page() │
     │ rules. No API call.      │   │ structured outputs + pydantic  │
     └────────────────────────┘   │ validation + one retry          │
                                    └───────────────┬─────────────────┘
                                                     │
                               ┌──────────────────────┼─────────────────────┐
                               ▼                        ▼                     ▼
                     rules/diataxis.yaml      rules/style.yaml       schemas.py (JSON schemas)
                     rules/style.yaml    -->   prompts.py (cached      matching models.py's
                     via rules_loader.py       system block)           pydantic models
                                                     │
                                                     ▼
                                    report.build_page_report()
                                    cost.compute_actual_cost()
                                                     │
                                                     ▼
                                report.to_json_dict() / render_markdown()
                                                     │
                                                     ▼
                                     out/<page>.json, out/<page>.md
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for every module's role and the reasoning behind each design decision.

## Install

Requires Python 3.11+.

### Get an API key

1. Go to the [Claude Console](https://platform.claude.com) and sign up or log in.
2. Open **API Keys** and generate one. It starts with `sk-ant-`.
3. The Claude API has no free tier -- new accounts need credits before any key will work. On the [Billing page](https://platform.claude.com/spending/billing), buy credits (minimum purchase is $5). If you have a Claude Max, Ultra, or Team subscription, you can claim its monthly API credits instead -- see [API credits for subscribers](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers).

This tool is cheap to run against: `estimate` makes no API calls at all, and `check`/`batch`/`eval` default to Claude Haiku 5.5, the cheapest current model. Checking all 16 synthetic sample pages costs well under a cent (see [Cost](#cost)).

### Set up the project

```bash
git clone <your-repo-url>
cd docscheck
python -m venv .venv
.venv\Scripts\activate        # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -e ".[dev]"
copy .env.example .env         # Windows; `cp .env.example .env` on macOS/Linux
# then edit .env and set ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

```bash
# Check one page, print a Markdown report to stdout
docs-quality-analyzer check samples/synthetic/tutorial-first-widget.md

# Check one page, write both the JSON and Markdown reports to a directory
docs-quality-analyzer check samples/synthetic/tutorial-first-widget.md --out out/

# Estimate cost for a whole directory -- no API calls at all
docs-quality-analyzer estimate samples/synthetic

# Check every page in a directory. Prompts for confirmation above 5 pages
# unless --yes is passed, after printing the estimated cost.
docs-quality-analyzer batch samples/synthetic --out out/

# Score classify-step accuracy against hand labels for one or more models
docs-quality-analyzer eval --labels eval/labels.csv --models haiku,sonnet

# Build the HTML report from a directory of JSON reports -- no API calls
docs-quality-analyzer site out/ --out docs/index.html --repo-url https://github.com/<you>/<repo>
```

`--model` accepts a short name (`haiku`, `sonnet`, `opus`) or a full model ID; see `config/models.yaml`. The default is `haiku` -- the cheapest current model -- on purpose; see [Cost](#cost).

### AEO score

The rules in `rules/aeo.yaml` restate the guidelines in Dynatrace's [How to write for AI search](https://styleguide.dynatrace.com/docs/best-practices/write-for-answer-engine-optimization). Each rule is tagged by who can judge it:

- **Code (3 rules):** "-ing" headings, emphasis other than bold, and paragraph length are measured from the Markdown, with thresholds set in the rules file.
- **Claude (12 rules):** judgment calls such as "key information in the first paragraph" or "sentences lead with the key term". Each rule spells out what *meets*, *partly*, and *fails* look like, so ratings stay consistent from page to page. Claude must quote the page as evidence before giving a rating, and the tool checks that each quote is actually on the page; a quote that isn't is flagged in the report.
- **Not applicable (1 rule):** ads and interruptions are features of a rendered web page, which a Markdown file doesn't contain.

Each rule is rated meets (1 point), partly (0.5), or fails (0). The page score is points earned over points possible, shown as 0-100%; rules rated N/A count toward neither. The score is not a single opaque number: the report lists every rule's rating, who judged it, and the evidence. If Claude's ratings fail, the report shows the code-measured rules but no overall score, since a score over only some rules would read as a full one.

The ratings are deliberately Claude's reading of the documented rules, not a human rater's: the rules file is the standard, and the score shows how a page measures up to it as written. Consistency so far: three Haiku runs on the same page scored 80%, 83%, and 83%, differing on one rule of 16. Scores for the real public pages are in [eval/AEO_RESULTS.md](eval/AEO_RESULTS.md).

### Why deterministic checks don't need a model

Whether a heading is empty, whether a code block has a language tag, whether a sentence is over 35 words: these are all questions a regex answers exactly, every time, for free. Spending an API call on them would be slower, cost real money, and -- because LLMs aren't perfectly reliable counters -- would occasionally be *less* accurate than the regex. Step 0 exists so the model is only ever asked to make judgments that genuinely require judgment: what Diátaxis type a page reads as, or whether a paragraph's tone fits a style rule. See `src/docs_quality_analyzer/checks_deterministic.py`.

### Cost

Nothing in this tool pads a prompt or guesses at cost after the fact. `estimate` and the `batch`/`eval` confirmation gate approximate cost from word counts before any API call; actual cost, reported per page, comes only from the API's real `usage` data (`cache_creation_input_tokens`, `cache_read_input_tokens`, `input_tokens`, `output_tokens`), run through `config/pricing.yaml` -- which records its source URL and retrieval date, since Claude pricing changes over time. See `src/docs_quality_analyzer/cost.py` and `src/docs_quality_analyzer/estimate.py`.

## Results

First real run, 2026-12-12: the classify step against 34 hand-labeled pages -- 16 synthetic and 18 real public pages from Anthropic, Dynatrace, Datadog, and Elastic (listed in `samples/public/sources.csv`). Full output, including confusion matrices and every disagreement, is in [eval/RESULTS.md](eval/RESULTS.md).

| | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|
| Accuracy, synthetic pages (16) | 16/16 | 16/16 |
| Accuracy, real pages (18) | 12/18 (67%) | 12/18 (67%) |
| Mixed-type precision / recall | 19% / 100% | 22% / 100% |
| Total cost | $0.028 | $0.51 |
| Average latency | 1.9 s | 1.3 s |
| Cache hit rate | 97% | 100% |

The synthetic pages were written to be clear examples of each type, so 16/16 says little; the real pages are the meaningful number. Both models flagged nearly every real page as mixed, where the human labels marked none as mixed -- either real-world docs rarely stay within one Diataxis type, or the classifier's threshold for "mixed" is too low. That question is open.

## Where Claude helps and where human judgment is still needed

TODO -- to be filled in from the actual disagreements an eval run surfaces (see the "Disagreements" section `eval/run_eval.py` writes to `eval/RESULTS.md`), not from a guess about what those disagreements will look like.

## Limitations

- The multi-action-step heuristic in Step 0 (`_check_multi_action_steps`) is intentionally simple -- it counts sentence breaks and "and"/"and then" joins -- and will both over- and under-flag steps a human reading them wouldn't. It's a cheap signal for a human to review, not a verdict.
- `estimate` and the batch/eval confirmation gate approximate token counts from word counts (`estimate_tokens_from_text`), not Claude's actual tokenizer. The real cost, reported after a run, can differ.
- `batch`'s output directory is flat: two pages with the same filename in different subdirectories will overwrite each other's report.
- The evaluation harness currently scores only the classify step (page type, confidence, mixed-type flag) against hand labels. It does not yet score the check step's findings against any ground truth, because no labeled "these are the correct findings for this page" dataset exists.
- AEO ratings reflect Claude's reading of `rules/aeo.yaml`, by design. Where a rule's meets/partly/fails wording is loose, the rating is only as precise as that wording; tightening the description is how to change the result.
- The code-measured AEO thresholds count long paragraphs and gerund headings in absolute terms or simple ratios, so very long pages can be marked down for a handful of exceptions.
- Haiku 5.5, Sonnet 5.5, and Opus 5.5 think before answering by default. That improves judgment calls but is most of each page's output tokens and latency (roughly a minute per page with all three steps on Haiku).
- `config/pricing.yaml` and `config/models.yaml` are a point-in-time snapshot (dated inside each file) of Anthropic's published pricing and model lineup. They will go stale; nothing in this project fetches pricing live.

## Next steps

- Run the classify and AEO calls concurrently; they're independent, and doing so would cut per-page latency.
- Consider scoring Step 2 finding quality (precision/recall against a hand-marked set of expected findings), not just the classify step.
- Consider a confidence threshold below which `is_mixed_type` or a low-confidence `page_type` triggers a required human review, rather than just reporting the number.

## License

MIT. See [LICENSE](LICENSE).
