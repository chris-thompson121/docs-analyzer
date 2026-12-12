"""Download the real public pages listed in samples/public/sources.csv.

These pages belong to their publishers, so they are gitignored and never
committed. Anyone who clones the repo runs this script to get the same
pages the eval was run against (pages can change upstream, so results may
drift over time).

Three ways a page is fetched (the `method` column):
  markdown  the site serves a Markdown copy at <url>.md
  html      no Markdown copy; convert the HTML page (needs the `samples` extra)
  notebook  a Jupyter notebook; keep text cells and code cells, drop outputs

Every page is then cleaned the same way, so the model sees only what a human
reader would see:
  - YAML frontmatter removed. Some sites put the answer in it
    (e.g. `type: explanation`), which would leak the label to the classifier.
    A title found there becomes the H1 if the body has none.
  - Notes addressed to AI readers removed (blockquotes pointing at llms.txt).
  - Markdoc anchor tags like `{% #overview %}` removed.

Usage:
    pip install -e ".[samples]"
    python scripts/fetch_public_samples.py [--only FILE ...]
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "samples" / "public"
USER_AGENT = "Mozilla/5.0 (docs-quality-analyzer sample fetcher)"


def http_get(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = resp.read()
        # Some sites (docs.datadoghq.com) gzip even when the request didn't ask for it.
        if resp.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        return body, resp.headers.get("Content-Type", "")


def fetch_markdown(url: str) -> str:
    body, ctype = http_get(url.rstrip("/") + ".md")
    text = body.decode("utf-8-sig")
    if "html" in ctype or re.match(r"\s*<(!doctype|html)", text, re.I):
        raise ValueError(f"{url}: no Markdown copy served (got {ctype})")
    return text


def fetch_html(url: str) -> str:
    try:
        from bs4 import BeautifulSoup
        from markdownify import markdownify
    except ImportError:
        sys.exit('HTML pages need the converter: pip install -e ".[samples]"')
    body, _ = http_get(url)
    soup = BeautifulSoup(body.decode("utf-8"), "html.parser")
    h1 = soup.find("h1")
    title = h1.get_text(" ", strip=True) if h1 else soup.title.get_text(strip=True)
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "svg", "button", "form"]):
        tag.decompose()
    for a in soup.select("a.hash-link"):  # Docusaurus "Direct link to" anchors
        a.decompose()
    main = soup.find("article") or soup.find("main") or soup.body
    if main.find("h1"):
        main.find("h1").decompose()
    md = markdownify(str(main), heading_style="ATX")
    md = re.sub(r"\[​?\]\(#[^)]*\)", "", md)
    return f"# {title}\n\n{md.strip()}\n"


def fetch_notebook(url: str) -> str:
    body, _ = http_get(url)
    nb = json.loads(body.decode("utf-8"))
    parts = []
    for cell in nb["cells"]:
        src = "".join(cell.get("source", [])).rstrip()
        if not src:
            continue
        if cell["cell_type"] == "markdown":
            parts.append(src + "\n")
        elif cell["cell_type"] == "code":
            parts.append(f"```python\n{src}\n```\n")
    return "\n".join(parts)


def clean(text: str) -> str:
    text = text.lstrip("﻿")
    title = None
    fm = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if fm:
        m = re.search(r'^title:\s*"?(.*?)"?\s*$', fm.group(1), re.M)
        title = m.group(1) if m else None
        text = text[fm.end():]
    text = re.sub(
        r"(?m)^(?:>.*\n)+",
        lambda b: "" if re.search(r"llms\.txt|Markdown version|documentation index", b.group(0), re.I) else b.group(0),
        text,
    )
    text = re.sub(r"\s*\{%[^%]*%\}", "", text)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(line.rstrip() for line in text.splitlines()))
    text = text.strip() + "\n"
    h1s = re.findall(r"(?m)^# (.+)$", text)
    if len(h1s) > 1 and h1s[0] == h1s[1]:
        text = text.replace(f"# {h1s[0]}\n", "", 1).lstrip()
    if not text.startswith("# ") and title:
        text = f"# {title}\n\n{text}"
    return text


FETCHERS = {"markdown": fetch_markdown, "html": fetch_html, "notebook": fetch_notebook}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="*", help="Fetch only these file names.")
    args = parser.parse_args(argv)

    with open(PUBLIC / "sources.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    failures = 0
    for row in rows:
        if args.only and row["file"] not in args.only:
            continue
        try:
            text = clean(FETCHERS[row["method"]](row["url"]))
        except Exception as exc:  # one bad page shouldn't stop the rest
            print(f"FAIL {row['file']}: {exc}")
            failures += 1
            continue
        (PUBLIC / row["file"]).write_text(text, encoding="utf-8")
        print(f"ok   {row['file']} ({len(text.split())} words)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
