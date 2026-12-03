"""Reading the publishing schedule from a CSV file."""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, List, Set

TELEGRAM_TEXT_LIMIT = 4096
REQUIRED_COLUMNS = ("publish_at", "text")


@dataclass(frozen=True)
class Post:
    post_id: str
    publish_at: datetime
    text: str


def parse_publish_at(value: str) -> datetime:
    """Parse an ISO 8601 timestamp. Naive values are treated as UTC."""
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def make_post_id(raw_time: str, text: str) -> str:
    """A stable id: the same row always gets the same id, so a post is never sent twice."""
    digest = hashlib.sha1(f"{raw_time.strip()}\n{text.strip()}".encode("utf-8")).hexdigest()
    return digest[:12]


def load_posts(path: str) -> List[Post]:
    posts: List[Post] = []
    with open(path, "r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"The CSV file must have the columns: {', '.join(REQUIRED_COLUMNS)} (missing: {', '.join(missing)})")
        for line_number, row in enumerate(reader, start=2):
            raw_time = (row.get("publish_at") or "").strip()
            text = (row.get("text") or "").strip()
            if not raw_time and not text:
                continue  # skip blank lines
            if not text:
                raise ValueError(f"line {line_number}: the text is empty")
            if len(text) > TELEGRAM_TEXT_LIMIT:
                raise ValueError(f"line {line_number}: the text is longer than {TELEGRAM_TEXT_LIMIT} characters")
            try:
                when = parse_publish_at(raw_time)
            except ValueError:
                raise ValueError(f"line {line_number}: invalid publish_at {raw_time!r} (use ISO 8601)") from None
            posts.append(Post(make_post_id(raw_time, text), when, text))
    return posts


def due_posts(posts: Iterable[Post], sent_ids: Set[str], now: datetime) -> List[Post]:
    """Posts whose time has come and that were not sent yet, oldest first."""
    return sorted(
        (post for post in posts if post.post_id not in sent_ids and post.publish_at <= now),
        key=lambda post: post.publish_at,
    )
