"""The live bot loop: poll Telegram, run the conversation, send reminders."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Callable, Optional

from .config import SalonConfig
from .flow import BookingFlow
from .reminders import send_due_reminders
from .store import Store
from .telegram import TelegramClient, TelegramError, parse_update


def run(
    client: TelegramClient,
    flow: BookingFlow,
    store: Store,
    config: SalonConfig,
    locale: str,
    now_fn: Callable[[], datetime] = datetime.now,
    sleep: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] = print,
    max_polls: Optional[int] = None,
    remind_every: float = 60.0,
) -> None:
    """Serve clients until interrupted (or until ``max_polls`` polls, which is what the tests use).

    One broken update or one failed reminder is logged and skipped - it never stops the bot.
    """
    offset: Optional[int] = None
    failures = 0
    polls = 0
    last_reminder_check: Optional[datetime] = None

    while max_polls is None or polls < max_polls:
        polls += 1
        try:
            updates = client.get_updates(offset)
            failures = 0
        except TelegramError as exc:
            failures += 1
            log(f"warning: {exc}")
            sleep(min(30.0, 2.0**failures))  # back off while Telegram or the network is down
            continue

        for update in updates:
            offset = update["update_id"] + 1  # confirm the update so Telegram does not send it again
            parsed = parse_update(update)
            if parsed is None:
                continue
            incoming, callback_id = parsed
            try:
                if callback_id:
                    client.answer_callback(callback_id)
                for reply in flow.handle(incoming, now_fn()):
                    client.send(incoming.chat_id, reply)
            except TelegramError as exc:
                log(f"warning: could not answer chat {incoming.chat_id}: {exc}")
            except Exception as exc:  # a bug in one conversation must not take the bot down
                log(f"error: update {update.get('update_id')} failed: {exc!r}")

        now = now_fn()
        if last_reminder_check is None or (now - last_reminder_check).total_seconds() >= remind_every:
            last_reminder_check = now
            try:
                send_due_reminders(store, config, locale, client.send, now)
            except TelegramError as exc:
                log(f"warning: reminders will be retried: {exc}")
