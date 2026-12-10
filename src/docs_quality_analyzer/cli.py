"""Command-line entry point for Docs Quality Analyzer.

Stub for now -- subcommands (check/batch/estimate/eval) are added in a
later milestone once the Claude API client and report renderer exist.
"""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docs-quality-analyzer")
    parser.add_subparsers(dest="command", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    print("docs-quality-analyzer: subcommands are not implemented yet.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
