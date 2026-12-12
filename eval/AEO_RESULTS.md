# AEO results

21 pages scored against `rules/aeo.yaml` on 2026-12-12 with claude-haiku-5-5. Total cost: $0.17.

Each rule is rated meets (1 point), partly (0.5), or fails (0); N/A rules don't count. Ratings for judgment-based rules are Claude's reading of the rule descriptions in `rules/aeo.yaml`; three rules are measured by code. Each page's full report, with the evidence quote and reason for every rating, is produced by `docs-quality-analyzer check <page> --out <dir>`.

## Pages

| Page | Type | Score | Meets | Partly | Fails | N/A | Quotes not found |
|---|---|---|---|---|---|---|---|
| explanation-dt-aeo | how-to | 83% | 11 | 3 | 1 | 1 | 0 |
| tutorial-es-vector-full-text | tutorial | 83% | 10 | 5 | 0 | 1 | 0 |
| explanation-dd-otel-w3c-blog | explanation | 80% | 10 | 4 | 1 | 1 | 0 |
| howto-cc-large-codebases | how-to | 80% | 9 | 6 | 0 | 1 | 0 |
| howto-cc-mcp | reference | 77% | 9 | 5 | 1 | 1 | 0 |
| howto-dt-log-based-metrics | how-to | 77% | 8 | 7 | 0 | 1 | 0 |
| explanation-dt-top-10-tips | explanation | 75% | 8 | 5 | 1 | 2 | 0 |
| landing-dd-docs-home | tutorial | 75% | 9 | 3 | 2 | 2 | 0 |
| explanation-dt-alerting-overview | explanation | 73% | 7 | 8 | 0 | 1 | 0 |
| howto-dd-agent-getting-started | explanation | 73% | 7 | 8 | 0 | 1 | 0 |
| reference-api-overview | reference | 73% | 8 | 6 | 1 | 1 | 1 |
| reference-cc-troubleshooting | how-to | 73% | 7 | 8 | 0 | 1 | 0 |
| howto-es-kibana-reporting | how-to | 70% | 6 | 9 | 0 | 1 | 1 |
| explanation-agent-skills-overview | explanation | 67% | 6 | 8 | 1 | 1 | 1 |
| howto-cc-troubleshoot-install | how-to | 67% | 6 | 8 | 1 | 1 | 3 |
| tutorial-crop-tool | how-to | 67% | 7 | 6 | 2 | 1 | 0 |
| explanation-es-ai-features | reference | 63% | 5 | 9 | 1 | 1 | 0 |
| reference-dt-style-guidelines | reference | 58% | 5 | 4 | 3 | 4 | 0 |
| tutorial-programmatic-tool-calling | tutorial | 57% | 4 | 9 | 2 | 1 | 0 |
| explanation-es-explore-analyze | explanation | 54% | 4 | 7 | 3 | 2 | 0 |
| explanation-dt-platform-engineering | explanation | 53% | 3 | 10 | 2 | 1 | 0 |

Average score: 70% across 21 scored pages.

## Rules across all pages

Sorted from the rule pages most often miss to the one they most often meet.

| Rule | Judged by | Meets | Partly | Fails | N/A | Average |
|---|---|---|---|---|---|---|
| Title names the reader's goal | claude | 9 | 4 | 8 | 0 | 52% |
| Signals of expertise and sources | claude | 3 | 15 | 2 | 1 | 52% |
| Key information in the first paragraph | claude | 5 | 14 | 2 | 0 | 57% |
| Sentences lead with the key term | claude | 4 | 17 | 0 | 0 | 60% |
| One content type per section | claude | 4 | 16 | 0 | 1 | 60% |
| Short paragraphs | code | 11 | 5 | 5 | 0 | 64% |
| Parallel lists and headings | claude | 7 | 14 | 0 | 0 | 67% |
| Headings use active verbs, not "-ing" | code | 10 | 10 | 1 | 0 | 71% |
| Simple, recognizable words | claude | 10 | 11 | 0 | 0 | 74% |
| Descriptive H2/H3 headings | claude | 13 | 8 | 0 | 0 | 81% |
| Lists for steps and sets of items | claude | 13 | 8 | 0 | 0 | 81% |
| Definitive, confident language | claude | 15 | 4 | 2 | 0 | 81% |
| Key information visible in the text | claude | 14 | 6 | 1 | 0 | 81% |
| Tables for data that compares items | claude | 13 | 4 | 0 | 4 | 88% |
| Bold for emphasis and UI names, nothing else | code | 18 | 2 | 1 | 0 | 90% |
| No ads or interruptions | not applicable | 0 | 0 | 0 | 21 | n/a |

## Page-by-rule grid

✓ meets, ½ partly, ✗ fails, – not applicable. Columns are rules, in `rules/aeo.yaml` order:

1. Title names the reader's goal
2. Key information in the first paragraph
3. Sentences lead with the key term
4. Simple, recognizable words
5. Parallel lists and headings
6. Descriptive H2/H3 headings
7. Headings use active verbs, not "-ing"
8. Lists for steps and sets of items
9. Bold for emphasis and UI names, nothing else
10. Tables for data that compares items
11. Short paragraphs
12. One content type per section
13. Definitive, confident language
14. Signals of expertise and sources
15. No ads or interruptions
16. Key information visible in the text

| Page | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| explanation-agent-skills-overview | ✗ | ½ | ½ | ½ | ½ | ½ | ½ | ✓ | ✓ | ✓ | ✓ | ½ | ✓ | ½ | – | ✓ |
| explanation-dd-otel-w3c-blog | ✓ | ½ | ½ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ½ | ½ | – | ✓ |
| explanation-dt-aeo | ✓ | ✓ | ½ | ✓ | ✓ | ✓ | ✓ | ✓ | ½ | ✓ | ½ | ✓ | ✓ | ✗ | – | ✓ |
| explanation-dt-alerting-overview | ½ | ½ | ½ | ½ | ✓ | ✓ | ½ | ✓ | ✓ | ½ | ✓ | ½ | ✓ | ½ | – | ✓ |
| explanation-dt-platform-engineering | ✗ | ½ | ✓ | ½ | ½ | ½ | ½ | ½ | ✓ | ✓ | ½ | ½ | ✗ | ½ | – | ½ |
| explanation-dt-top-10-tips | ✗ | ½ | ½ | ½ | ½ | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ½ | – | ✓ |
| explanation-es-ai-features | ✗ | ½ | ½ | ½ | ✓ | ✓ | ½ | ½ | ✓ | ½ | ✓ | ½ | ✓ | ½ | – | ½ |
| explanation-es-explore-analyze | ✓ | ½ | ½ | ½ | ½ | ½ | ✗ | ✓ | ✓ | – | ✓ | ½ | ✗ | ✗ | – | ½ |
| howto-cc-large-codebases | ✓ | ½ | ½ | ✓ | ½ | ✓ | ✓ | ½ | ✓ | ✓ | ✓ | ½ | ✓ | ½ | – | ✓ |
| howto-cc-mcp | ✓ | ✓ | ½ | ½ | ½ | ✓ | ½ | ✓ | ✓ | ✓ | ✗ | ½ | ✓ | ✓ | – | ✓ |
| howto-cc-troubleshoot-install | ✓ | ½ | ½ | ½ | ½ | ✓ | ½ | ✓ | ✓ | ✓ | ✗ | ½ | ½ | ½ | – | ✓ |
| howto-dd-agent-getting-started | ½ | ½ | ½ | ✓ | ½ | ½ | ½ | ✓ | ✓ | ✓ | ✓ | ½ | ✓ | ½ | – | ✓ |
| howto-dt-log-based-metrics | ✓ | ½ | ½ | ½ | ½ | ½ | ✓ | ✓ | ✓ | ✓ | ✓ | ½ | ✓ | ½ | – | ✓ |
| howto-es-kibana-reporting | ½ | ½ | ½ | ✓ | ½ | ✓ | ½ | ✓ | ½ | ✓ | ½ | ½ | ✓ | ½ | – | ✓ |
| landing-dd-docs-home | ✗ | ✗ | ½ | ✓ | ✓ | ½ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | ½ | – | ✓ |
| reference-api-overview | ✗ | ✓ | ✓ | ½ | ½ | ✓ | ✓ | ½ | ✓ | ✓ | ✓ | ½ | ✓ | ½ | – | ½ |
| reference-cc-troubleshooting | ½ | ½ | ½ | ✓ | ✓ | ✓ | ✓ | ½ | ✓ | ✓ | ½ | ½ | ½ | ½ | – | ✓ |
| reference-dt-style-guidelines | ✗ | ✗ | ½ | ✓ | ½ | ½ | ✓ | ½ | ✓ | – | ✓ | – | ✓ | – | – | ✗ |
| tutorial-crop-tool | ✓ | ½ | ✓ | ✓ | ½ | ✓ | ½ | ✓ | ✗ | ½ | ✗ | ½ | ✓ | ✓ | – | ½ |
| tutorial-es-vector-full-text | ✓ | ✓ | ✓ | ✓ | ½ | ✓ | ✓ | ½ | ✓ | ✓ | ½ | ½ | ✓ | ✓ | – | ½ |
| tutorial-programmatic-tool-calling | ✗ | ✓ | ½ | ½ | ✓ | ½ | ½ | ½ | ✓ | ½ | ✗ | ½ | ½ | ½ | – | ✓ |
