"""The booking conversation: a small state machine driven by messages and button presses.

It knows nothing about Telegram. It takes an :class:`Incoming` event and returns :class:`Reply` objects,
so the same logic runs in the terminal, in tests and behind the real bot.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Callable, Dict, List, Optional, Tuple

from .config import SalonConfig, Service
from .messages import format_day, format_when, message
from .slots import free_starts
from .store import SlotTaken, Store

MAX_CALLBACK_BYTES = 64  # Telegram's limit for the data behind an inline button
DAYS_PER_ROW = 2
TIMES_PER_ROW = 3


@dataclass(frozen=True)
class Button:
    label: str
    data: str

    def __post_init__(self) -> None:
        if len(self.data.encode("utf-8")) > MAX_CALLBACK_BYTES:
            raise ValueError("button data is longer than Telegram allows (64 bytes)")


@dataclass
class Reply:
    text: str
    buttons: List[List[Button]] = field(default_factory=list)


@dataclass(frozen=True)
class Incoming:
    """A text message (``text``) or a button press (``data``) from one chat."""

    chat_id: int
    text: Optional[str] = None
    data: Optional[str] = None
    name: str = ""


def _parse_day(value: str) -> Optional[date]:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _parse_clock(value: str) -> Optional[time]:
    try:
        return time.fromisoformat(value)
    except ValueError:
        return None


def _rows(buttons: List[Button], per_row: int) -> List[List[Button]]:
    return [buttons[index : index + per_row] for index in range(0, len(buttons), per_row)]


class BookingFlow:
    def __init__(
        self,
        config: SalonConfig,
        store: Store,
        locale: str = "en",
        notify_owner: Optional[Callable[[str], None]] = None,
    ) -> None:
        message(locale, "welcome", greeting_name="", salon="")  # fail early on an unknown language
        self.config = config
        self.store = store
        self.locale = locale
        self.notify_owner = notify_owner
        self._state: Dict[int, Dict[str, str]] = {}  # what each chat has picked so far

    # -- entry point ---------------------------------------------------------------------------

    def handle(self, incoming: Incoming, now: datetime) -> List[Reply]:
        if incoming.data is not None:
            return self._on_button(incoming, now)
        return self._on_text(incoming, now)

    # -- helpers -------------------------------------------------------------------------------

    def _t(self, key: str, **values: object) -> str:
        return message(self.locale, key, **values)

    def _when(self, moment: datetime) -> str:
        return format_when(self.locale, moment)

    def _menu_row(self) -> List[Button]:
        return [Button(self._t("menu_book"), "book"), Button(self._t("menu_my"), "my")]

    def _with_menu(self, text: str) -> List[Reply]:
        return [Reply(text, [self._menu_row()])]

    def _restart(self, chat_id: int) -> List[Reply]:
        self._state.pop(chat_id, None)
        return self._with_menu(self._t("restart"))

    def _service_name(self, service_id: str) -> str:
        service = self.config.service(service_id)
        return service.name if service else service_id

    def _free_days(self, service: Service, now: datetime) -> List[date]:
        days = []
        for offset in range(self.config.days_ahead + 1):
            day = now.date() + timedelta(days=offset)
            if free_starts(self.config, day, service, self.store.busy_intervals(day), now):
                days.append(day)
        return days

    def _free_starts(self, service: Service, day: date, now: datetime) -> List[datetime]:
        return free_starts(self.config, day, service, self.store.busy_intervals(day), now)

    def _picked(self, chat_id: int) -> Optional[Tuple[Service, datetime]]:
        """The service and start time a chat has chosen, if it got that far."""
        state = self._state.get(chat_id) or {}
        service = self.config.service(state.get("service", ""))
        day = _parse_day(state.get("day", ""))
        clock = _parse_clock(state.get("time", ""))
        if service is None or day is None or clock is None:
            return None
        return service, datetime.combine(day, clock)

    # -- text ----------------------------------------------------------------------------------

    def _on_text(self, incoming: Incoming, now: datetime) -> List[Reply]:
        words = (incoming.text or "").split()
        command = words[0].split("@")[0].lower() if words else ""
        if command == "/start":
            self._state.pop(incoming.chat_id, None)
            greeting = f", {incoming.name}" if incoming.name else ""
            return self._with_menu(self._t("welcome", greeting_name=greeting, salon=self.config.name))
        if command == "/book":
            return self._service_list(incoming.chat_id)
        if command == "/my":
            return self._my_bookings(incoming.chat_id, now)
        if command == "/help":
            return self._with_menu(self._t("help"))
        return self._with_menu(self._t("unknown"))

    # -- buttons -------------------------------------------------------------------------------

    def _on_button(self, incoming: Incoming, now: datetime) -> List[Reply]:
        kind, _, argument = (incoming.data or "").partition(":")
        chat_id = incoming.chat_id
        if kind == "menu":
            return self._with_menu(self._t("menu_prompt"))
        if kind == "book":
            return self._service_list(chat_id)
        if kind == "my":
            return self._my_bookings(chat_id, now)
        if kind == "svc":
            service = self.config.service(argument)
            return self._day_list(chat_id, service, now) if service else self._restart(chat_id)
        if kind == "day":
            return self._pick_day(chat_id, argument, now)
        if kind == "time":
            return self._pick_time(chat_id, argument, now)
        if kind == "yes":
            return self._confirm(incoming, now)
        if kind == "no":
            self._state.pop(chat_id, None)
            return self._with_menu(self._t("aborted"))
        if kind == "cancel":
            return self._cancel(chat_id, argument, now)
        return self._restart(chat_id)

    def _service_list(self, chat_id: int) -> List[Reply]:
        self._state.pop(chat_id, None)
        rows = [
            [
                Button(
                    f"{service.name} · {service.minutes} {self._t('minutes')} · {self.config.money(service.price)}",
                    f"svc:{service.id}",
                )
            ]
            for service in self.config.services
        ]
        return [Reply(self._t("choose_service"), rows)]

    def _day_list(self, chat_id: int, service: Service, now: datetime) -> List[Reply]:
        days = self._free_days(service, now)
        if not days:
            self._state.pop(chat_id, None)
            return self._with_menu(self._t("no_days", service=service.name, days=self.config.days_ahead))
        self._state[chat_id] = {"service": service.id}
        buttons = [Button(format_day(self.locale, day), f"day:{day.isoformat()}") for day in days]
        rows = _rows(buttons, DAYS_PER_ROW) + [[Button(self._t("back"), "book")]]
        return [Reply(self._t("choose_day", service=service.name), rows)]

    def _pick_day(self, chat_id: int, argument: str, now: datetime) -> List[Reply]:
        state = self._state.get(chat_id)
        service = self.config.service(state.get("service", "")) if state else None
        if service is None:
            return self._restart(chat_id)
        day = _parse_day(argument)
        if day is None or day not in self._free_days(service, now):
            return self._day_list(chat_id, service, now)  # the day filled up while the client was thinking
        return self._time_list(chat_id, service, day, now)

    def _time_list(
        self, chat_id: int, service: Service, day: date, now: datetime, notice: Optional[str] = None
    ) -> List[Reply]:
        starts = self._free_starts(service, day, now)
        if not starts:
            return self._day_list(chat_id, service, now)
        self._state[chat_id] = {"service": service.id, "day": day.isoformat()}
        buttons = [Button(start.strftime("%H:%M"), f"time:{start:%H:%M}") for start in starts]
        rows = _rows(buttons, TIMES_PER_ROW) + [[Button(self._t("back"), f"svc:{service.id}")]]
        text = self._t("choose_time", service=service.name, day=format_day(self.locale, day))
        if notice:
            text = f"{notice}\n\n{text}"
        return [Reply(text, rows)]

    def _pick_time(self, chat_id: int, argument: str, now: datetime) -> List[Reply]:
        state = self._state.get(chat_id)
        service = self.config.service(state.get("service", "")) if state else None
        day = _parse_day(state.get("day", "")) if state else None
        clock = _parse_clock(argument)
        if service is None or day is None or clock is None:
            return self._restart(chat_id)
        start = datetime.combine(day, clock)
        if start not in self._free_starts(service, day, now):
            return self._time_list(chat_id, service, day, now, notice=self._t("slot_taken"))
        state["time"] = argument
        text = self._t("confirm", service=service.name, price=self.config.money(service.price), when=self._when(start))
        return [Reply(text, [[Button(self._t("yes"), "yes"), Button(self._t("no"), "no")]])]

    def _confirm(self, incoming: Incoming, now: datetime) -> List[Reply]:
        chat_id = incoming.chat_id
        picked = self._picked(chat_id)
        if picked is None:
            return self._restart(chat_id)
        service, start = picked
        if start not in self._free_starts(service, start.date(), now):
            return self._time_list(chat_id, service, start.date(), now, notice=self._t("slot_taken"))
        client = incoming.name or "Guest"
        try:
            self.store.add_booking(
                chat_id, client, service.id, start, start + timedelta(minutes=service.minutes), created_at=now
            )
        except SlotTaken:  # somebody else saved it between our check and the insert
            return self._time_list(chat_id, service, start.date(), now, notice=self._t("slot_taken"))
        self._state.pop(chat_id, None)
        if self.notify_owner:
            self.notify_owner(self._t("owner_new", client=client, service=service.name, when=self._when(start)))
        return self._with_menu(self._t("booked", service=service.name, when=self._when(start), salon=self.config.name))

    def _my_bookings(self, chat_id: int, now: datetime) -> List[Reply]:
        bookings = self.store.upcoming(chat_id, now)
        if not bookings:
            return self._with_menu(self._t("no_bookings"))
        lines = [self._t("your_bookings")]
        rows = []
        for booking in bookings:
            when = self._when(booking.starts_at)
            lines.append(f"- {self._service_name(booking.service_id)}, {when}")
            rows.append([Button(self._t("cancel", when=when), f"cancel:{booking.id}")])
        rows.append(self._menu_row())
        return [Reply("\n".join(lines), rows)]

    def _cancel(self, chat_id: int, argument: str, now: datetime) -> List[Reply]:
        try:
            booking = self.store.get(int(argument))
        except ValueError:
            booking = None
        # only the client who made the booking can cancel it
        if booking is None or booking.chat_id != chat_id or not self.store.cancel(booking.id, chat_id):
            return self._with_menu(self._t("cancel_failed"))
        service, when = self._service_name(booking.service_id), self._when(booking.starts_at)
        if self.notify_owner:
            self.notify_owner(self._t("owner_cancelled", client=booking.client_name, service=service, when=when))
        return self._with_menu(self._t("cancelled", service=service, when=when))
