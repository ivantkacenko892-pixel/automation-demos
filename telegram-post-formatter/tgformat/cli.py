"""Command line interface: format a post from a file or stdin."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .core import TELEGRAM_LIMIT, extract_hashtags, format_post


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tgformat", description="Convert Markdown to Telegram HTML messages.")
    parser.add_argument("file", nargs="?", default="-", help="input file (default: stdin)")
    parser.add_argument("--limit", type=int, default=TELEGRAM_LIMIT, help="maximum characters per message")
    parser.add_argument("--hashtag", action="append", default=[], help="add this hashtag if the text does not have it")
    parser.add_argument("--json", action="store_true", help="print a JSON object instead of plain text")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.file == "-":
            source = sys.stdin.read()
        else:
            with open(args.file, "r", encoding="utf-8") as handle:
                source = handle.read()
        messages = format_post(source, limit=args.limit, extra_hashtags=args.hashtag)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"messages": messages, "hashtags": extract_hashtags(source)}, ensure_ascii=False, indent=2))
    else:
        for number, message in enumerate(messages, start=1):
            if len(messages) > 1:
                print(f"----- message {number}/{len(messages)} ({len(message)} chars) -----")
            print(message)
    return 0
