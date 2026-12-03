"""Command line interface of the webhook relay."""

from __future__ import annotations

import argparse
import os
import sys
from typing import List, Optional

from .server import create_server
from .telegram import TelegramClient, TelegramError

DEFAULT_TEMPLATE = "<b>{{ title }}</b>\n{{ message }}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="relay", description="Forward signed webhooks to Telegram.")
    parser.add_argument("--host", default="127.0.0.1", help="interface to listen on (default: localhost only)")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--template", default=DEFAULT_TEMPLATE, help="message template with {{ placeholders }}")
    parser.add_argument("--template-file", help="read the template from a file instead")
    parser.add_argument("--send", action="store_true", help="really send to Telegram (default: dry run)")
    return parser


def dry_run_sender(text: str, parse_mode: Optional[str]) -> None:
    print("--- dry run: message would be sent ---")
    print(text)
    print("--------------------------------------")


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    secret = os.environ.get("WEBHOOK_SECRET", "")
    if not secret:
        print("error: set the WEBHOOK_SECRET environment variable", file=sys.stderr)
        return 1
    try:
        if args.template_file:
            with open(args.template_file, "r", encoding="utf-8") as handle:
                template = handle.read()
        else:
            template = args.template
        if args.send:
            sender = TelegramClient.from_env().send_message
        else:
            sender = dry_run_sender
        server = create_server(args.host, args.port, secret, template, sender)
    except (TelegramError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    mode = "live" if args.send else "dry run"
    print(f"Listening on http://{args.host}:{args.port}/webhook ({mode}). Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()
    return 0
