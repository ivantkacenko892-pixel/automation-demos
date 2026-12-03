"""A tiny, safe message template engine: ``{{ path.to.value }}``."""

from __future__ import annotations

import html
import json
import re
from typing import Any

_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}")


def lookup(data: Any, path: str) -> str:
    """Find a value by a dotted path (``user.name``, ``items.0.title``). Missing values give ''."""
    current = data
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return ""
    if current is None:
        return ""
    if isinstance(current, (dict, list)):
        return json.dumps(current, ensure_ascii=False)
    return str(current)


def has_content(template: str, payload: dict) -> bool:
    """False when the template uses placeholders but the payload fills none of them."""
    names = _PLACEHOLDER.findall(template)
    return not names or any(lookup(payload, name) for name in names)


def render(template: str, payload: dict, escape: bool = True) -> str:
    """Fill the placeholders. Values are HTML-escaped; the template itself is trusted."""

    def replace(match: "re.Match[str]") -> str:
        value = lookup(payload, match.group(1))
        return html.escape(value, quote=False) if escape else value

    return _PLACEHOLDER.sub(replace, template)
