"""Command line interface of the news digest bot."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterable, List, Optional

from .dedupe import SeenStore, select_new
from .feeds import Item, fetch_feed, parse_feed
from .format import format_digest
from .telegram import DryRunClient, TelegramClient, TelegramError

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        config = json.load(handle)
    feeds = config.get("feeds")
    if not isinstance(feeds, list) or not feeds:
        raise ValueError("The config must contain a non-empty 'feeds' list")
    for feed in feeds:
        if "url" not in feed:
            raise ValueError("Every feed needs a 'url'")
    return config


def collect_items(feeds: Iterable[dict], fetch: Callable[[str], bytes]) -> List[Item]:
    items: List[Item] = []
    for feed in feeds:
        name = feed.get("name") or feed["url"]
        try:
            items.extend(parse_feed(fetch(feed["url"]), source=name))
        except Exception as exc:  # one broken feed must not stop the whole run
            print(f"warning: {name}: {exc}", file=sys.stderr)
    return items


def filter_recent(items: Iterable[Item], max_age_hours: float, now: datetime) -> List[Item]:
    cutoff = now - timedelta(hours=max_age_hours)
    return [item for item in items if item.published is None or item.published >= cutoff]


def filter_keywords(items: Iterable[Item], keywords: Iterable[str]) -> List[Item]:
    needles = [word.casefold() for word in keywords if word.strip()]
    if not needles:
        return list(items)
    return [
        item
        for item in items
        if any(needle in f"{item.title} {item.summary}".casefold() for needle in needles)
    ]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="digest", description="Build a news digest and post it to Telegram.")
    parser.add_argument("--config", default="feeds.json", help="JSON file with the list of feeds")
    parser.add_argument("--state", default="state.json", help="where already published links are stored")
    parser.add_argument("--send", action="store_true", help="really send to Telegram (default: dry run)")
    parser.add_argument("--limit", type=int, default=10, help="maximum number of items in the digest")
    parser.add_argument("--keyword", action="append", default=[], help="keep only items that mention this word")
    parser.add_argument("--max-age-hours", type=float, default=48.0, help="ignore items older than this")
    parser.add_argument("--title", default="News digest", help="digest heading")
    return parser


def run(args, fetch=fetch_feed, client=None, now: Optional[datetime] = None) -> int:
    now = now or datetime.now(timezone.utc)
    config = load_config(args.config)
    items = collect_items(config["feeds"], fetch)
    items = filter_recent(items, args.max_age_hours, now)
    items = filter_keywords(items, args.keyword)

    store = SeenStore(args.state)
    fresh = select_new(items, store)
    fresh.sort(key=lambda item: item.published or EPOCH, reverse=True)
    fresh = fresh[: args.limit]

    messages = format_digest(fresh, title=args.title, max_items=args.limit)
    if not messages:
        print("Nothing new to send.")
        return 0

    if client is None:
        client = TelegramClient.from_env() if args.send else DryRunClient()
    for message in messages:
        client.send_message(message)

    if args.send:
        store.add_many(fresh)
        store.save()
        print(f"Sent {len(fresh)} item(s) in {len(messages)} message(s).")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except (TelegramError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
