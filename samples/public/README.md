# Public samples

Real, public documentation pages from other publishers, used to check the classifier against human judgment. Each page is labeled by hand in `eval/labels.csv` (columns: `path`, `human_type`, `human_mixed`).

The pages are committed as they were fetched, so the eval can be rerun against exactly the text the recorded results came from. `sources.csv` lists each page's file name, source URL, and how it's fetched. To re-fetch the current versions:

```bash
pip install -e ".[samples]"
python scripts/fetch_public_samples.py
```

The script strips frontmatter (some sites put the page's type there, which would leak the answer to the classifier) and notes aimed at AI readers, so the model sees only what a human reader sees. Pages change upstream, so a fresh fetch may not match the pages the recorded results were based on.

Unlike `samples/synthetic/`, nothing here is generated. Every label is a human judgment call, not a guess at what the model will say. That's what makes the numbers in `eval/RESULTS.md` worth anything.

To add a page: add a row to `sources.csv`, run the script with `--only <file>`, and add your label to `eval/labels.csv`. Don't add internal or confidential documentation.

Two pages are fetched but deliberately not labeled: `landing-dd-docs-home.md` and `reference-dt-style-guidelines.md` are navigation pages, which fit none of the four Diátaxis types.
