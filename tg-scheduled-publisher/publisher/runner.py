"""Publishing the posts that are due."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Callable, List, Optional, Sequence

from .schedule import Post, due_posts
from .state import SentStore


def publish_due(
    posts: Sequence[Post],
    store: SentStore,
    client,
    now: datetime,
    max_per_run: int = 5,
    delay_seconds: float = 1.0,
    parse_mode: Optional[str] = None,
    sleep: Callable[[float], None] = time.sleep,
    remember: bool = True,
) -> List[Post]:
    """Send every due post (at most ``max_per_run``) and remember it.

    The state is saved after each post, so a crash in the middle of a run
    never causes the already published posts to be sent again.
    With ``remember=False`` (dry run) the state is left untouched.
    """
    published: List[Post] = []
    batch = due_posts(posts, store.ids(), now)[:max_per_run]
    for position, post in enumerate(batch):
        client.send_message(post.text, parse_mode=parse_mode)
        if remember:
            store.mark(post.post_id, now)
            store.save()
        published.append(post)
        if delay_seconds and position < len(batch) - 1:
            sleep(delay_seconds)  # pause only between posts, not after the last one
    return published
