# Interview notes

Questions an interviewer might reasonably ask about this code, and where the answer lives. Locations only -- read the code itself for the answer; don't trust a paraphrase of it written in advance.

1. **How do you get structured output from Claude, why not forced tool use, and why validate with Pydantic if the schema is already enforced?**
   `src/docs_quality_analyzer/schemas.py` (schemas), `src/docs_quality_analyzer/llm_client.py` (module docstring, `_call_structured`, `_validate`), `src/docs_quality_analyzer/models.py` (`_lowercase_enum`).

2. **What happens when the model's response doesn't match the schema, or it refuses, or runs out of tokens?**
   `src/docs_quality_analyzer/llm_client.py` (`_call_structured`'s retry branch, `_NO_RETRY_STOP_REASONS`, `_validate`), `tests/test_llm_client.py` (the retry and double-failure tests).

3. **How is prompt caching wired in, and how do you know whether it actually applied?**
   `src/docs_quality_analyzer/llm_client.py` (the `system` block's `cache_control`), `src/docs_quality_analyzer/usage.py` (`TokenUsage.cache_applied`), `src/docs_quality_analyzer/report.py` (`render_markdown`'s "Cache applied" line).

4. **Why is `PageReport` a plain dataclass while `Finding`/`ClassifyResult`/`CheckResult` are Pydantic models?**
   `src/docs_quality_analyzer/report.py` (module docstring), `src/docs_quality_analyzer/models.py`.

5. **How does the tool decide a run is "big enough" to ask for confirmation, and how is that tested without a real terminal prompt?**
   `src/docs_quality_analyzer/confirmation.py`, `tests/test_cli.py` (`confirm_batch_run` tests, which inject a fake `input_func`).

6. **How is cost computed, and how is Claude Haiku 5.5's long-context pricing tier handled?**
   `src/docs_quality_analyzer/cost.py` (`compute_actual_cost`, `_is_long_context`), `config/pricing.yaml`, `tests/test_cost.py` (the threshold tests on both sides of 100,000 tokens).

7. **What does the evaluation harness actually measure, and what does it deliberately not measure?**
   `src/docs_quality_analyzer/evaluation.py` (module docstring, `compute_metrics`), `eval/labels.csv`, `eval/run_eval.py`.

8. **How do the tests run with no network access and no API key?**
   `tests/fakes.py` (`FakeAnthropicClient`), `src/docs_quality_analyzer/client_factory.py` (the one function that constructs a real client, which tests monkeypatch instead of calling).

9. **Why are classification and checking two separate calls instead of one combined call?**
   `src/docs_quality_analyzer/schemas.py` (two distinct schemas), `src/docs_quality_analyzer/llm_client.py` (`classify_page`, `check_page`), `src/docs_quality_analyzer/prompts.py` (the check step's system prompt depends on the classify step's output).

10. **What's the known weak point in the deterministic checks, and what would you change?**
    `src/docs_quality_analyzer/checks_deterministic.py` (`_check_multi_action_steps` docstring), `README.md` (Limitations section).

11. **Why not just ask Claude for an AEO score out of 100?**
    `src/docs_quality_analyzer/aeo.py` (module docstring, `AEOResult.score`), `rules/aeo.yaml` (the meets/partly/fails descriptions).

12. **How do you know Claude's AEO ratings are grounded in the page and not invented?**
    `src/docs_quality_analyzer/aeo.py` (`evidence_is_on_page`), `src/docs_quality_analyzer/schemas.py` (`build_aeo_schema` property order), `tests/test_aeo.py`.

13. **A run failed with no clear error. What was it, and what did you change?**
    `src/docs_quality_analyzer/llm_client.py` (the `*_MAX_TOKENS` comment: thinking tokens count toward `max_tokens`), `src/docs_quality_analyzer/estimate.py` (output-token assumptions).

14. **Your cost report once doubled the real bill. How?**
    `src/docs_quality_analyzer/cost.py` (`compute_requests_cost` docstring: Haiku 5.5's long-context rate is decided per request, not on a page's summed usage), `src/docs_quality_analyzer/llm_client.py` (`LLMCallResult.request_usages`), `tests/test_cost.py`.
