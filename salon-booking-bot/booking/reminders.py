"""Reminders: fewer no-shows without anybody making phone calls."""

from __future__ import annotations

from datetime import datetime
from typing import Callable

from .config import SalonConfig
from .flow import Reply
from .messages import format_when, message
from .store import Store


def send_due_reminders(
    store: Store,
    config: SalonConfig,
    locale: str,
    send: Callable[[int, Reply], None],
    now: datetime,
) -> int:
    """Remind every client whose visit starts within ``config.reminder_hours``. Returns how many were sent.

    A booking is marked as reminded only after ``send`` succeeded, so a network error means "try again on
    the next run" and a successful run never sends the same reminder twice.
    """
    sent = 0
    for booking in store.due_reminders(now, config.reminder_hours):
        service = config.service(booking.service_id)
        text = message(
            locale,
            "reminder",
            service=service.name if service else booking.service_id,
            salon=config.name,
            when=format_when(locale, booking.starts_at),
        )
        send(booking.chat_id, Reply(text))
        store.mark_reminded(booking.id)
        sent += 1
    return sent
