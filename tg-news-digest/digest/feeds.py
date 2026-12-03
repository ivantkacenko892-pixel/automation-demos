"""Fetching and parsing of RSS 2.0 and Atom feeds (standard library only)."""

from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List, Optional, Union

USER_AGENT = "tg-news-digest/0.1"
MAX_FEED_BYTES = 5 * 1024 * 1024
ATOM = "{http://www.w3.org/2005/Atom}"


@dataclass(frozen=True)
class Item:
    """A single news item taken from a feed."""

    title: str
    link: str
    source: str
    published: Optional[datetime] = None
    summary: str = ""


def _text(element: Optional[ET.Element]) -> str:
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def parse_date(value: str) -> Optional[datetime]:
    """Parse an RFC 822 (RSS) or ISO 8601 (Atom) date into an aware UTC datetime."""
    value = value.strip()
    if not value:
        return None
    parsed: Optional[datetime]
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        parsed = None
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _parse_rss(channel: ET.Element, source: str) -> List[Item]:
    source = source or _text(channel.find("title"))
    items: List[Item] = []
    for node in channel.findall("item"):
        title = _text(node.find("title"))
        link = _text(node.find("link"))
        if not title or not link:
            continue
        items.append(
            Item(
                title=title,
                link=link,
                source=source,
                published=parse_date(_text(node.find("pubDate"))),
                summary=_text(node.find("description")),
            )
        )
    return items


def _atom_link(entry: ET.Element) -> str:
    fallback = ""
    for link in entry.findall(f"{ATOM}link"):
        href = link.get("href", "").strip()
        if not href:
            continue
        if link.get("rel", "alternate") == "alternate":
            return href
        fallback = fallback or href
    return fallback


def _parse_atom(root: ET.Element, source: str) -> List[Item]:
    source = source or _text(root.find(f"{ATOM}title"))
    items: List[Item] = []
    for entry in root.findall(f"{ATOM}entry"):
        title = _text(entry.find(f"{ATOM}title"))
        link = _atom_link(entry)
        if not title or not link:
            continue
        date_text = _text(entry.find(f"{ATOM}published")) or _text(entry.find(f"{ATOM}updated"))
        summary = _text(entry.find(f"{ATOM}summary")) or _text(entry.find(f"{ATOM}content"))
        items.append(
            Item(title=title, link=link, source=source, published=parse_date(date_text), summary=summary)
        )
    return items


def parse_feed(xml_data: Union[str, bytes], source: str = "") -> List[Item]:
    """Parse RSS 2.0 or Atom XML into a list of items.

    Raises ValueError when the document is neither RSS nor Atom.
    """
    if isinstance(xml_data, str):
        xml_data = xml_data.encode("utf-8")
    root = ET.fromstring(xml_data)
    if root.tag == f"{ATOM}feed":
        return _parse_atom(root, source)
    channel = root.find("channel")
    if root.tag == "rss" and channel is not None:
        return _parse_rss(channel, source)
    raise ValueError("Unsupported feed format: expected RSS 2.0 or Atom")


def fetch_feed(url: str, timeout: float = 15.0) -> bytes:
    """Download a feed. The response size is capped to avoid surprises."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(MAX_FEED_BYTES + 1)
    if len(data) > MAX_FEED_BYTES:
        raise ValueError(f"Feed is larger than {MAX_FEED_BYTES} bytes: {url}")
    return data
