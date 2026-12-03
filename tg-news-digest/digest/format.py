"""Formatting a digest as Telegram HTML messages."""

from __future__ import annotations

from html import escape
from typing import List, Sequence

from .feeds import Item

TELEGRAM_LIMIT = 4096
MAX_TITLE_CHARS = 300


def _text(value: str) -> str:
    """Escape text for Telegram HTML. Only & < > need escaping; quotes stay readable (no &#x27;)."""
    return escape(value, quote=False)


def _href(url: str) -> str:
    """Make a URL safe inside href="...": escape & < > and percent-encode quote characters."""
    return _text(url).replace('"', "%22").replace("'", "%27")


def format_item(item: Item, index: int) -> str:
    title = item.title.strip()
    if len(title) > MAX_TITLE_CHARS:
        title = title[: MAX_TITLE_CHARS - 1] + "…"
    source = _text(item.source) if item.source else ""
    suffix = f" <i>({source})</i>" if source else ""
    return f'{index}. <a href="{_href(item.link)}">{_text(title)}</a>{suffix}'


def format_digest(
    items: Sequence[Item],
    title: str = "News digest",
    max_items: int = 10,
    limit: int = TELEGRAM_LIMIT,
) -> List[str]:
    """Return one or more messages, each not longer than ``limit`` characters."""
    selected = list(items)[:max_items]
    if not selected:
        return []
    header = f"<b>{_text(title)}</b>"
    messages: List[str] = []
    current = header
    for index, item in enumerate(selected, start=1):
        line = format_item(item, index)
        candidate = f"{current}\n\n{line}"
        if len(candidate) > limit and current != header:
            messages.append(current)
            current = line
        else:
            current = candidate
    messages.append(current)
    return messages
