"""Scripted chats with the real conversation logic.

Used by the offline demo, by the tests and by the video renderer, so what you see in the demo and in the
video is produced by the same code that serves real clients - not a mock-up.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Sequence, Tuple

from .config import SalonConfig
from .flow import BookingFlow, Button, Incoming, Reply
from .reminders import send_due_reminders
from .store import Store

# A Monday morning; the demo salon is closed on Mondays, so the first free day is Tuesday 14 January.
DEMO_NOW = datetime(2025, 1, 13, 9, 0)
DEMO_REMIND_AT = datetime(2025, 1, 13, 11, 30)  # within 24 hours of the Tuesday 11:00 visit

DEMO_STEPS: Tuple[Tuple[str, str], ...] = (
    ("say", "/start"),
    ("tap", "Book"),
    ("tap", "Haircut"),
    ("tap", "Tue 14"),
    ("tap", "11:00"),
    ("tap", "Yes"),
)


@dataclass(frozen=True)
class Event:
    """One thing that happened: ``client`` typed, ``tap`` pressed a button, ``bot`` answered,
    ``owner`` notified the salon owner, ``reminder`` was sent to the client."""

    kind: str
    text: str
    buttons: Tuple[Tuple[str, ...], ...] = ()


class Chat:
    """One simulated client talking to a :class:`BookingFlow`."""

    def __init__(
        self,
        flow: BookingFlow,
        chat_id: int,
        name: str,
        now: datetime,
        events: Optional[List[Event]] = None,
    ) -> None:
        self.flow = flow
        self.chat_id = chat_id
        self.name = name
        self.now = now
        self.events: List[Event] = events if events is not None else []
        self._buttons: List[Button] = []  # what is on the client's screen right now

    def _deliver(self, incoming: Incoming) -> List[Reply]:
        replies = self.flow.handle(incoming, self.now)
        for reply in replies:
            rows = tuple(tuple(button.label for button in row) for row in reply.buttons)
            self.events.append(Event("bot", reply.text, rows))
        self._buttons = [button for row in replies[-1].buttons for button in row] if replies else []
        return replies

    def say(self, text: str) -> List[Reply]:
        self.events.append(Event("client", text))
        return self._deliver(Incoming(self.chat_id, text=text, name=self.name))

    def tap(self, label_start: str) -> List[Reply]:
        """Press the button on screen whose label starts with ``label_start``."""
        button = next((item for item in self._buttons if item.label.startswith(label_start)), None)
        if button is None:
            raise LookupError(f"there is no button starting with {label_start!r} on the screen")
        self.events.append(Event("tap", button.label))
        return self._deliver(Incoming(self.chat_id, data=button.data, name=self.name))


def seed_demo_store(store: Store) -> None:
    """Two bookings by other clients on Tuesday, so the demo shows a realistic list of free times."""
    store.add_booking(101, "Marcus", "haircut", datetime(2025, 1, 14, 10, 0), datetime(2025, 1, 14, 10, 45), DEMO_NOW)
    store.add_booking(102, "Julia", "manicure", datetime(2025, 1, 14, 12, 0), datetime(2025, 1, 14, 13, 0), DEMO_NOW)


def play(
    config: SalonConfig,
    store: Store,
    locale: str,
    now: datetime,
    steps: Sequence[Tuple[str, str]],
    chat_id: int = 1,
    name: str = "Anna",
    remind_at: Optional[datetime] = None,
) -> List[Event]:
    """Run a script of ``("say", text)`` and ``("tap", label start)`` steps and return everything that happened."""
    events: List[Event] = []
    flow = BookingFlow(config, store, locale, notify_owner=lambda text: events.append(Event("owner", text)))
    chat = Chat(flow, chat_id, name, now, events)
    for kind, value in steps:
        if kind == "say":
            chat.say(value)
        elif kind == "tap":
            chat.tap(value)
        else:
            raise ValueError(f"unknown step {kind!r}; use 'say' or 'tap'")
    if remind_at is not None:

        def deliver(recipient: int, reply: Reply) -> None:
            if recipient == chat_id:  # reminders for other clients go to their chats, not into this transcript
                events.append(Event("reminder", reply.text))

        send_due_reminders(store, config, locale, deliver, remind_at)
    return events


def format_transcript(events: Sequence[Event], client_name: str) -> str:
    lines = []
    for event in events:
        if event.kind == "client":
            lines.append(f"{client_name}: {event.text}")
        elif event.kind == "tap":
            lines.append(f"{client_name} taps [{event.text}]")
        elif event.kind == "bot":
            text_lines = event.text.splitlines() or [""]
            lines.append(f"Bot: {text_lines[0]}")
            lines.extend(f"     {line}".rstrip() for line in text_lines[1:])
            for row in event.buttons:
                lines.append("     " + " ".join(f"[{label}]" for label in row))
        elif event.kind == "owner":
            lines.append(f"  -> salon owner is notified: {event.text}")
        elif event.kind == "reminder":
            reminder_lines = event.text.splitlines()
            lines.append(f"  -> reminder sent to {client_name}: {reminder_lines[0]}")
            lines.extend(f"     {line}" for line in reminder_lines[1:])
    return "\n".join(lines)
