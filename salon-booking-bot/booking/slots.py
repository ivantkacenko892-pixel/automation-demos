"""Which start times can a client still pick?"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Iterable, List, Tuple

from .config import SalonConfig, Service

Interval = Tuple[datetime, datetime]


def overlaps(start: datetime, end: datetime, busy: Iterable[Interval]) -> bool:
    """True if [start, end) touches any busy interval (back-to-back bookings do not overlap)."""
    return any(start < busy_end and busy_start < end for busy_start, busy_end in busy)


def free_starts(
    config: SalonConfig,
    day: date,
    service: Service,
    busy: Iterable[Interval],
    now: datetime,
) -> List[datetime]:
    """Start times on ``day`` where ``service`` fits before closing, clear of ``busy`` and not too soon."""
    hours = config.opening_hours.get(day.weekday())
    if hours is None:
        return []
    busy = list(busy)
    opens, closes = hours
    closing = datetime.combine(day, closes)
    earliest = now + timedelta(minutes=config.lead_minutes)
    duration = timedelta(minutes=service.minutes)
    step = timedelta(minutes=config.step_minutes)

    starts = []
    start = datetime.combine(day, opens)
    while start + duration <= closing:
        if start >= earliest and not overlaps(start, start + duration, busy):
            starts.append(start)
        start += step
    return starts
