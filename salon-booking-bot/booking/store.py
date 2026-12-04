"""SQLite storage for bookings. One chair / one master; add a ``master_id`` column to extend it."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from .slots import Interval

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id     INTEGER NOT NULL,
    client_name TEXT    NOT NULL,
    service_id  TEXT    NOT NULL,
    starts_at   TEXT    NOT NULL,
    ends_at     TEXT    NOT NULL,
    status      TEXT    NOT NULL DEFAULT 'booked',
    reminded    INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL
)
"""


class SlotTaken(Exception):
    """Raised when the requested time overlaps a booking that already exists."""


@dataclass(frozen=True)
class Booking:
    id: int
    chat_id: int
    client_name: str
    service_id: str
    starts_at: datetime
    ends_at: datetime


def _text(moment: datetime) -> str:
    # fixed-width ISO strings sort in time order, so plain string comparison in SQL is correct
    return moment.replace(microsecond=0).isoformat(timespec="seconds")


def _booking(row: sqlite3.Row) -> Booking:
    return Booking(
        id=row["id"],
        chat_id=row["chat_id"],
        client_name=row["client_name"],
        service_id=row["service_id"],
        starts_at=datetime.fromisoformat(row["starts_at"]),
        ends_at=datetime.fromisoformat(row["ends_at"]),
    )


class Store:
    def __init__(self, path: str = ":memory:") -> None:
        # autocommit mode: transactions are opened explicitly where several statements must stay together
        self._db = sqlite3.connect(path, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute(SCHEMA)

    def close(self) -> None:
        self._db.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def add_booking(
        self,
        chat_id: int,
        client_name: str,
        service_id: str,
        starts_at: datetime,
        ends_at: datetime,
        created_at: datetime,
    ) -> Booking:
        """Save a booking, or raise :class:`SlotTaken`. The check and the insert are one transaction."""
        self._db.execute("BEGIN IMMEDIATE")
        try:
            clash = self._db.execute(
                "SELECT 1 FROM bookings WHERE status = 'booked' AND starts_at < ? AND ends_at > ? LIMIT 1",
                (_text(ends_at), _text(starts_at)),
            ).fetchone()
            if clash is not None:
                raise SlotTaken("that time is already booked")
            cursor = self._db.execute(
                "INSERT INTO bookings (chat_id, client_name, service_id, starts_at, ends_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (chat_id, client_name, service_id, _text(starts_at), _text(ends_at), _text(created_at)),
            )
            booking_id = cursor.lastrowid
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        return Booking(booking_id, chat_id, client_name, service_id, starts_at, ends_at)

    def get(self, booking_id: int) -> Optional[Booking]:
        row = self._db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        return _booking(row) if row else None

    def busy_intervals(self, day) -> List[Interval]:
        """Active bookings that start on ``day``."""
        begin = datetime.combine(day, datetime.min.time())
        rows = self._db.execute(
            "SELECT starts_at, ends_at FROM bookings WHERE status = 'booked' AND starts_at >= ? AND starts_at < ?",
            (_text(begin), _text(begin + timedelta(days=1))),
        ).fetchall()
        return [(datetime.fromisoformat(row["starts_at"]), datetime.fromisoformat(row["ends_at"])) for row in rows]

    def upcoming(self, chat_id: int, now: datetime) -> List[Booking]:
        rows = self._db.execute(
            "SELECT * FROM bookings WHERE chat_id = ? AND status = 'booked' AND ends_at > ? ORDER BY starts_at",
            (chat_id, _text(now)),
        ).fetchall()
        return [_booking(row) for row in rows]

    def cancel(self, booking_id: int, chat_id: int) -> bool:
        """Cancel a booking of this client. False if it does not exist, is not theirs or is already cancelled."""
        cursor = self._db.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ? AND chat_id = ? AND status = 'booked'",
            (booking_id, chat_id),
        )
        return cursor.rowcount == 1

    def due_reminders(self, now: datetime, hours: int) -> List[Booking]:
        """Active bookings that start within ``hours`` from ``now`` and were not reminded yet."""
        rows = self._db.execute(
            "SELECT * FROM bookings WHERE status = 'booked' AND reminded = 0 AND starts_at > ? AND starts_at <= ?"
            " ORDER BY starts_at",
            (_text(now), _text(now + timedelta(hours=hours))),
        ).fetchall()
        return [_booking(row) for row in rows]

    def mark_reminded(self, booking_id: int) -> None:
        self._db.execute("UPDATE bookings SET reminded = 1 WHERE id = ?", (booking_id,))

    def counts(self) -> Tuple[int, int]:
        """(active bookings, cancelled bookings) - handy for the demo output."""
        row = self._db.execute(
            "SELECT SUM(status = 'booked') AS active, SUM(status = 'cancelled') AS cancelled FROM bookings"
        ).fetchone()
        return int(row["active"] or 0), int(row["cancelled"] or 0)
