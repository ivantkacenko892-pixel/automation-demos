"""Salon configuration: services, opening hours and booking rules."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import time
from typing import Any, Dict, Optional, Tuple

WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
CURRENCY_SYMBOLS = {"EUR": "€", "USD": "$", "UAH": "₴", "GBP": "£"}
SERVICE_ID = re.compile(r"^[a-z0-9_-]{1,32}$")  # ends up in Telegram callback data (64 bytes max)

DEFAULT_CONFIG_DATA: Dict[str, Any] = {
    "name": "Salon Lumen",
    "currency": "EUR",
    "step_minutes": 30,
    "lead_minutes": 120,
    "days_ahead": 14,
    "reminder_hours": 24,
    "opening_hours": {
        "tue": ["10:00", "18:00"],
        "wed": ["10:00", "18:00"],
        "thu": ["10:00", "18:00"],
        "fri": ["10:00", "18:00"],
        "sat": ["10:00", "16:00"],
    },
    "services": [
        {"id": "haircut", "name": "Haircut", "minutes": 45, "price": 35},
        {"id": "coloring", "name": "Coloring", "minutes": 120, "price": 90},
        {"id": "manicure", "name": "Manicure", "minutes": 60, "price": 30},
        {"id": "beard", "name": "Beard trim", "minutes": 30, "price": 15},
    ],
}


@dataclass(frozen=True)
class Service:
    id: str
    name: str
    minutes: int
    price: float


@dataclass(frozen=True)
class SalonConfig:
    name: str
    services: Tuple[Service, ...]
    opening_hours: Dict[int, Tuple[time, time]]  # weekday (Monday = 0) -> (opens, closes); a missing day is closed
    step_minutes: int = 30  # start times are offered on this grid
    lead_minutes: int = 120  # nobody can book a time that starts sooner than this
    days_ahead: int = 14
    reminder_hours: int = 24
    currency: str = "EUR"

    def service(self, service_id: str) -> Optional[Service]:
        for item in self.services:
            if item.id == service_id:
                return item
        return None

    def money(self, amount: float) -> str:
        return f"{amount:g} {CURRENCY_SYMBOLS.get(self.currency, self.currency)}"


def _whole_number(data: Dict[str, Any], key: str, default: int, low: int, high: int) -> int:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{key} must be a whole number from {low} to {high}")
    return value


def _parse_hours(data: Any) -> Dict[int, Tuple[time, time]]:
    if not isinstance(data, dict) or not data:
        raise ValueError("opening_hours must list at least one day, e.g. {\"tue\": [\"10:00\", \"18:00\"]}")
    hours: Dict[int, Tuple[time, time]] = {}
    for key, value in data.items():
        if key not in WEEKDAYS:
            raise ValueError(f"unknown weekday {key!r} in opening_hours (use {', '.join(WEEKDAYS)})")
        try:
            opens, closes = (time.fromisoformat(item) for item in value)
        except (TypeError, ValueError):
            raise ValueError(f"opening_hours[{key!r}] must look like [\"10:00\", \"18:00\"]") from None
        if opens >= closes:
            raise ValueError(f"opening_hours[{key!r}]: the salon must open before it closes")
        hours[WEEKDAYS.index(key)] = (opens, closes)
    return hours


def _parse_services(data: Any) -> Tuple[Service, ...]:
    if not isinstance(data, list) or not data:
        raise ValueError("services must be a non-empty list")
    services = []
    seen = set()
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("every service must be an object with id, name, minutes and price")
        service_id, name = item.get("id"), item.get("name")
        minutes, price = item.get("minutes"), item.get("price")
        if not isinstance(service_id, str) or not SERVICE_ID.match(service_id):
            raise ValueError(f"service id {service_id!r} must be 1-32 characters: a-z, 0-9, _ or -")
        if service_id in seen:
            raise ValueError(f"service id {service_id!r} is used twice")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"service {service_id!r} needs a name")
        if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
            raise ValueError(f"service {service_id!r}: minutes must be a positive whole number")
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
            raise ValueError(f"service {service_id!r}: price must be a number, 0 or more")
        seen.add(service_id)
        services.append(Service(service_id, name.strip(), minutes, price))
    return tuple(services)


def config_from_dict(data: Any) -> SalonConfig:
    if not isinstance(data, dict):
        raise ValueError("the configuration must be a JSON object")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name is required")
    currency = data.get("currency", "EUR")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("currency must be a code such as EUR")
    return SalonConfig(
        name=name.strip(),
        services=_parse_services(data.get("services")),
        opening_hours=_parse_hours(data.get("opening_hours")),
        step_minutes=_whole_number(data, "step_minutes", 30, 5, 120),
        lead_minutes=_whole_number(data, "lead_minutes", 120, 0, 24 * 60),
        days_ahead=_whole_number(data, "days_ahead", 14, 1, 60),
        reminder_hours=_whole_number(data, "reminder_hours", 24, 1, 72),
        currency=currency.strip().upper(),
    )


def load_config(path: Optional[str] = None) -> SalonConfig:
    """Load the salon configuration from a JSON file (the built-in demo salon when ``path`` is None)."""
    if path is None:
        return config_from_dict(DEFAULT_CONFIG_DATA)
    with open(path, "r", encoding="utf-8") as handle:
        try:
            data = json.load(handle)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}: not valid JSON ({exc.msg})") from None
    return config_from_dict(data)
