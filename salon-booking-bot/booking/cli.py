"""Command line interface of the booking bot."""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from typing import Callable, List, Optional

from .bot import run
from .config import SalonConfig, load_config
from .console import run_console
from .flow import BookingFlow, Reply
from .messages import LOCALES
from .store import Store
from .telegram import TelegramClient, TelegramError

LIVE_DB = "bookings.db"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="booking",
        description="Appointment booking bot. By default you chat with it in the terminal; nothing is sent anywhere.",
    )
    parser.add_argument("--config", help="salon JSON file (default: the built-in demo salon)")
    parser.add_argument("--db", help=f"SQLite file for the bookings (default: memory, or {LIVE_DB} with --live)")
    parser.add_argument("--lang", default="en", choices=sorted(LOCALES), help="language of the bot")
    parser.add_argument(
        "--live", action="store_true", help="really run the Telegram bot (needs TELEGRAM_BOT_TOKEN; default: console chat)"
    )
    return parser


def _owner_chat_id() -> Optional[int]:
    value = os.environ.get("OWNER_CHAT_ID", "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValueError("OWNER_CHAT_ID must be a number (your Telegram chat id)") from None


def _run_live(
    args: argparse.Namespace, config: SalonConfig, client: Optional[TelegramClient], max_polls: Optional[int]
) -> int:
    client = client or TelegramClient.from_env()
    owner = _owner_chat_id()
    with Store(args.db or LIVE_DB) as store:

        def notify_owner(text: str) -> None:
            if owner is None:
                return
            try:
                client.send(owner, Reply(text))
            except TelegramError as exc:  # a failed notification must not undo the booking
                print(f"warning: could not notify the owner: {exc}")

        flow = BookingFlow(config, store, args.lang, notify_owner=notify_owner)
        owner_note = "the owner is notified of every booking" if owner is not None else "set OWNER_CHAT_ID to be notified"
        print(f"{config.name}: bot is running ({owner_note}). Press Ctrl+C to stop.")
        run(client, flow, store, config, args.lang, max_polls=max_polls)
    return 0


def main(
    argv: Optional[List[str]] = None,
    client: Optional[TelegramClient] = None,
    input_fn: Callable[[str], str] = input,
    max_polls: Optional[int] = None,
) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        if args.live:
            return _run_live(args, config, client, max_polls)
        with Store(args.db or ":memory:") as store:
            run_console(BookingFlow(config, store, args.lang), input_fn=input_fn)
        return 0
    except KeyboardInterrupt:
        print("Stopped.")
        return 0
    except (TelegramError, ValueError, OSError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
