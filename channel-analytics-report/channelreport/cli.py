"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .core import load_metrics, render_markdown, summarize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="channelreport", description="Build a Markdown report from a CSV of post metrics.")
    parser.add_argument("file", help="CSV with the columns published_at,views[,reactions,forwards,text]")
    parser.add_argument("--top", type=int, default=5, help="how many top posts to list (default: 5)")
    parser.add_argument("--title", default="Channel report")
    parser.add_argument("--utc-offset", type=float, default=0.0, help="show times in this UTC offset in hours, e.g. 1 for CET")
    parser.add_argument("-o", "--output", help="write the report to this file instead of printing it")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.top < 1:
        print("error: --top must be at least 1", file=sys.stderr)
        return 1
    try:
        posts = load_metrics(args.file, args.utc_offset)
        report = render_markdown(summarize(posts, top=args.top), title=args.title, utc_offset_hours=args.utc_offset)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(report)
            print(f"Report written to {args.output} ({len(posts)} posts).")
        else:
            print(report)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
