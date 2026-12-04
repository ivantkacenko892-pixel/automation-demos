"""Offline demo of the booking bot: no Telegram, no token, nothing leaves your computer.

It plays three short scenes with the same conversation logic that serves real clients:
a booking with the owner notification and the reminder, two clients fighting for one time slot,
and a cancellation.

    python examples/demo.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from booking.config import load_config  # noqa: E402
from booking.flow import BookingFlow  # noqa: E402
from booking.simulator import (  # noqa: E402
    DEMO_NOW,
    DEMO_REMIND_AT,
    DEMO_STEPS,
    Chat,
    Event,
    format_transcript,
    play,
    seed_demo_store,
)
from booking.store import Store  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # the demo prints "€" and "·" even on a Windows console

    config = load_config()
    with Store() as store:
        seed_demo_store(store)  # Marcus (10:00) and Julia (12:00) already booked Tuesday

        print("1) Anna books a haircut in six taps; the owner is told, a reminder goes out the day before")
        events = play(config, store, "en", DEMO_NOW, DEMO_STEPS, remind_at=DEMO_REMIND_AT)
        print(format_transcript(events, "Anna"))

        print("\n2) Leo and Mia both pick Tuesday 13:00; Mia confirms first, so Leo's screen is out of date")
        flow = BookingFlow(config, store, "en")
        leo, mia = Chat(flow, 2, "Leo", DEMO_NOW), Chat(flow, 3, "Mia", DEMO_NOW)
        for chat in (leo, mia):
            chat.say("/book")
            chat.tap("Haircut")
            chat.tap("Tue 14")
            chat.tap("13:00")
        mia.tap("Yes")
        leo.tap("Yes")
        print(format_transcript(mia.events[-2:], "Mia"))
        print(format_transcript(leo.events[-2:], "Leo"))

        print("\n3) Anna cancels her visit; the time is free again")
        owner_events = []
        flow = BookingFlow(config, store, "en", notify_owner=lambda text: owner_events.append(Event("owner", text)))
        anna = Chat(flow, 1, "Anna", DEMO_NOW)
        anna.say("/my")
        anna.tap("Cancel")
        print(format_transcript(anna.events + owner_events, "Anna"))

        active, cancelled = store.counts()
        print(f"\nDatabase: {active} active booking(s), {cancelled} cancelled. No time slot is booked twice.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
