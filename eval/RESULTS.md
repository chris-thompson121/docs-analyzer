# Evaluation results

Run against the hand-labeled pages in eval/labels.csv. Every number below comes from a real API run (see eval/run_eval.py), not an estimate.

## claude-haiku-5-5
- Pages evaluated: 34
- Classification accuracy: 82.4%
- Mixed-type precision: 19.0%
- Mixed-type recall: 100.0%
- Average latency: 1.93s
- Total cost: $0.0284
- Average cost per page: $0.00084
- Cache hit rate: 97.1%

### Confusion matrix (rows: human label, columns: predicted)

| | tutorial | how-to | reference | explanation | none |
|---|---|---|---|---|---|
| **tutorial** | 6 | 1 | 0 | 0 | 0 |
| **how-to** | 0 | 8 | 2 | 0 | 0 |
| **reference** | 0 | 1 | 5 | 0 | 0 |
| **explanation** | 0 | 1 | 1 | 9 | 0 |

## claude-sonnet-5-5
- Pages evaluated: 34
- Classification accuracy: 82.4%
- Mixed-type precision: 22.2%
- Mixed-type recall: 100.0%
- Average latency: 1.30s
- Total cost: $0.5064
- Average cost per page: $0.01490
- Cache hit rate: 100.0%

### Confusion matrix (rows: human label, columns: predicted)

| | tutorial | how-to | reference | explanation | none |
|---|---|---|---|---|---|
| **tutorial** | 7 | 0 | 0 | 0 | 0 |
| **how-to** | 0 | 8 | 1 | 1 | 0 |
| **reference** | 0 | 1 | 5 | 0 | 0 |
| **explanation** | 0 | 1 | 2 | 8 | 0 |

## Disagreements

Pages where a model disagreed with the human label or with another model. Review these by hand -- they're the cases where the model's judgment and a human's diverge.

| path | human | claude-haiku-5-5 | claude-sonnet-5-5 |
|---|---|---|---|
| samples/public/explanation-agent-skills-overview.md | explanation | explanation (mixed) | explanation (mixed) |
| samples/public/explanation-dt-aeo.md | explanation | how-to (mixed) | how-to (mixed) |
| samples/public/explanation-dt-alerting-overview.md | explanation | explanation (mixed) | explanation |
| samples/public/explanation-dt-platform-engineering.md | explanation | explanation (mixed) | explanation (mixed) |
| samples/public/explanation-dt-top-10-tips.md | explanation | explanation (mixed) | reference (mixed) |
| samples/public/explanation-es-ai-features.md | explanation | reference (mixed) | reference |
| samples/public/howto-cc-large-codebases.md | how-to | how-to (mixed) | how-to (mixed) |
| samples/public/howto-cc-mcp.md | how-to | reference (mixed) | reference (mixed) |
| samples/public/howto-cc-troubleshoot-install.md | how-to | how-to (mixed) | how-to (mixed) |
| samples/public/howto-dd-agent-getting-started.md | how-to | reference (mixed) | explanation (mixed) |
| samples/public/howto-dt-log-based-metrics.md | how-to | how-to (mixed) | how-to (mixed) |
| samples/public/howto-es-kibana-reporting.md | how-to | how-to (mixed) | how-to (mixed) |
| samples/public/reference-api-overview.md | reference | reference (mixed) | reference (mixed) |
| samples/public/reference-cc-troubleshooting.md | reference | how-to (mixed) | how-to (mixed) |
| samples/public/tutorial-crop-tool.md | tutorial | how-to (mixed) | tutorial (mixed) |
| samples/public/tutorial-es-vector-full-text.md | tutorial | tutorial (mixed) | tutorial |
| samples/public/tutorial-programmatic-tool-calling.md | tutorial | tutorial (mixed) | tutorial (mixed) |
