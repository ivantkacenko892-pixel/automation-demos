"""Loading metrics, computing statistics and rendering a Markdown report."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from statistics import mean, median
from typing import Callable, Dict, List, Sequence, Tuple

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
REQUIRED_COLUMNS = ("published_at", "views")


@dataclass(frozen=True)
class PostMetrics:
    published_at: datetime
    views: int
    reactions: int = 0
    forwards: int = 0
    text: str = ""

    @property
    def engagement_rate(self) -> float:
        """(reactions + forwards) / views; 0 for posts without views."""
        return (self.reactions + self.forwards) / self.views if self.views else 0.0


def _to_int(value: str, line: int, column: str) -> int:
    cleaned = (value or "").strip().replace(" ", "").replace(",", "")
    if not cleaned:
        return 0
    try:
        number = int(cleaned)
    except ValueError:
        raise ValueError(f"line {line}: '{column}' must be a whole number, got {value!r}") from None
    if number < 0:
        raise ValueError(f"line {line}: '{column}' cannot be negative")
    return number


def load_metrics(path: str, utc_offset_hours: float = 0.0) -> List[PostMetrics]:
    """Read a CSV with the columns ``published_at, views`` and optionally ``reactions, forwards, text``.

    Times are converted to the requested UTC offset so that "best hour" is shown in local time.
    """
    local = timezone(timedelta(hours=utc_offset_hours))
    posts: List[PostMetrics] = []
    with open(path, "r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"the CSV file needs the columns {', '.join(REQUIRED_COLUMNS)} (missing: {', '.join(missing)})")
        for line, row in enumerate(reader, start=2):
            raw_time = (row.get("published_at") or "").strip()
            if not raw_time and not (row.get("views") or "").strip():
                continue  # blank line
            try:
                moment = datetime.fromisoformat(raw_time.replace("Z", "+00:00"))
            except ValueError:
                raise ValueError(f"line {line}: invalid published_at {raw_time!r} (use ISO 8601)") from None
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            posts.append(
                PostMetrics(
                    published_at=moment.astimezone(local),
                    views=_to_int(row.get("views", ""), line, "views"),
                    reactions=_to_int(row.get("reactions", ""), line, "reactions"),
                    forwards=_to_int(row.get("forwards", ""), line, "forwards"),
                    text=(row.get("text") or "").strip(),
                )
            )
    return posts


def _average_views(posts: Sequence[PostMetrics], key: Callable[[PostMetrics], int]) -> Dict[int, Tuple[float, int]]:
    groups: Dict[int, List[int]] = {}
    for post in posts:
        groups.setdefault(key(post), []).append(post.views)
    return {group: (mean(values), len(values)) for group, values in groups.items()}


def _best(averages: Dict[int, Tuple[float, int]], limit: int = 3) -> List[Tuple[int, float, int]]:
    ranked = sorted(averages.items(), key=lambda item: (-item[1][0], item[0]))
    return [(group, average, count) for group, (average, count) in ranked[:limit]]


def summarize(posts: Sequence[PostMetrics], top: int = 5) -> dict:
    """Compute the numbers of the report."""
    if not posts:
        raise ValueError("there are no posts to analyse")
    views = [post.views for post in posts]
    rated = [post for post in posts if post.views > 0]
    return {
        "post_count": len(posts),
        "period_start": min(post.published_at for post in posts).date(),
        "period_end": max(post.published_at for post in posts).date(),
        "total_views": sum(views),
        "avg_views": mean(views),
        "median_views": median(views),
        "total_reactions": sum(post.reactions for post in posts),
        "total_forwards": sum(post.forwards for post in posts),
        "avg_engagement_rate": mean(post.engagement_rate for post in rated) if rated else 0.0,
        "best_hours": _best(_average_views(posts, lambda post: post.published_at.hour)),
        "best_weekdays": _best(_average_views(posts, lambda post: post.published_at.weekday())),
        "top_by_views": sorted(posts, key=lambda post: (-post.views, post.published_at))[:top],
        "top_by_engagement": sorted(rated, key=lambda post: (-post.engagement_rate, -post.views))[:top],
    }


def _snippet(text: str, limit: int = 60) -> str:
    flat = " ".join(text.split()).replace("|", "\\|")
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _offset_label(hours: float) -> str:
    return "UTC" if hours == 0 else f"UTC{hours:+g}"


def _post_table(posts: Sequence[PostMetrics]) -> List[str]:
    lines = ["| # | Date | Views | Engagement | Text |", "| ---: | --- | ---: | ---: | --- |"]
    for number, post in enumerate(posts, start=1):
        lines.append(
            f"| {number} | {post.published_at:%Y-%m-%d %H:%M} | {post.views:,} | "
            f"{post.engagement_rate:.1%} | {_snippet(post.text)} |"
        )
    return lines


def render_markdown(summary: dict, title: str = "Channel report", utc_offset_hours: float = 0.0) -> str:
    """Render the summary as a Markdown document."""
    lines = [
        f"# {title}",
        "",
        f"Period: {summary['period_start']} - {summary['period_end']} ({_offset_label(utc_offset_hours)})  ",
        f"Posts analysed: {summary['post_count']}",
        "",
        "## Key numbers",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total views | {summary['total_views']:,} |",
        f"| Average views per post | {summary['avg_views']:,.1f} |",
        f"| Median views per post | {summary['median_views']:,.1f} |",
        f"| Total reactions | {summary['total_reactions']:,} |",
        f"| Total forwards | {summary['total_forwards']:,} |",
        f"| Average engagement rate | {summary['avg_engagement_rate']:.1%} |",
        "",
        "Engagement rate = (reactions + forwards) / views.",
        "",
        "## Best hours to post",
        "",
        "| Hour | Average views | Posts |",
        "| --- | ---: | ---: |",
    ]
    lines += [f"| {hour:02d}:00 | {average:,.0f} | {count} |" for hour, average, count in summary["best_hours"]]
    lines += ["", "## Best days to post", "", "| Day | Average views | Posts |", "| --- | ---: | ---: |"]
    lines += [f"| {WEEKDAYS[day]} | {average:,.0f} | {count} |" for day, average, count in summary["best_weekdays"]]
    lines += ["", "## Top posts by views", ""] + _post_table(summary["top_by_views"])
    lines += ["", "## Top posts by engagement", ""] + _post_table(summary["top_by_engagement"])
    return "\n".join(lines) + "\n"
