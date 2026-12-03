"""Command line interface of the scheduled publisher."""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from typing import List, Optional

from .runner import publish_due
from .schedule import load_posts
from .state import SentStore
from .telegram import DryRunClient, TelegramClient, TelegramError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="publisher", description="Publish due posts from a CSV schedule to Telegram.")
    parser.add_argument("--posts", default="posts.csv", help="CSV file with the columns publish_at,text")
    parser.add_argument("--state", default="state.json", help="where the ids of published posts are stored")
    parser.add_argument("--send", action="store_true", help="really publish (default: dry run)")
    parser.add_argument("--html", action="store_true", help="treat the post text as Telegram HTML")
    parser.add_argument("--max-per-run", type=int, default=5, help="safety limit for one run")
    parser.add_argument("--loop", type=float, default=0.0, metavar="SECONDS", help="keep running and check the schedule every N seconds")
    return parser


def run_once(args, client=None, now: Optional[datetime] = None, sleep=time.sleep) -> int:
    now = now or datetime.now(timezone.utc)
    posts = load_posts(args.posts)
    store = SentStore(args.state)
    if client is None:
        client = TelegramClient.from_env() if args.send else DryRunClient()
    published = publish_due(
        posts,
        store,
        client,
        now,
        max_per_run=args.max_per_run,
        delay_seconds=1.0 if args.send else 0.0,
        parse_mode="HTML" if args.html else None,
        sleep=sleep,
        remember=args.send,
    )
    verb = "Published" if args.send else "Would publish"
    print(f"{verb} {len(published)} post(s); {len(posts)} in the schedule.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.loop > 0:
            print(f"Checking the schedule every {args.loop:g} seconds. Press Ctrl+C to stop.")
            while True:
                run_once(args)
                time.sleep(args.loop)
        return run_once(args)
    except KeyboardInterrupt:
        print("Stopped.")
        return 0
    except (TelegramError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
