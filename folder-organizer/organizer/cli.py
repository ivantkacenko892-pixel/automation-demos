"""Command line interface."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from typing import List, Optional

from .core import apply_moves, default_log_path, plan_moves, undo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="organizer", description="Sort the files of a folder into sub-folders.")
    parser.add_argument("folder", nargs="?", help="the folder to organise")
    parser.add_argument("--by", choices=("type", "date"), default="type", help="sort by file type or by month (default: type)")
    parser.add_argument("--apply", action="store_true", help="really move the files (default: only show the plan)")
    parser.add_argument("--undo", metavar="LOG", help="restore the files listed in an undo log")
    return parser


def main(argv: Optional[List[str]] = None, now: Optional[datetime] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.undo:
            restored = undo(args.undo)
            print(f"Restored {restored} file(s).")
            return 0
        if not args.folder:
            parser.error("a folder is required (or use --undo LOG)")
        moves = plan_moves(args.folder, by=args.by)
        if not moves:
            print("Nothing to organise.")
            return 0
        for move in moves:
            print(f"{os.path.relpath(move.src, args.folder)}  ->  {os.path.relpath(move.dst, args.folder)}")
        if not args.apply:
            print(f"\nDry run: {len(moves)} file(s) would be moved. Add --apply to do it.")
            return 0
        log_path = default_log_path(args.folder, now or datetime.now())
        done = apply_moves(moves, log_path)
        print(f"\nMoved {len(done)} file(s). To undo: python -m organizer --undo \"{log_path}\"")
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
