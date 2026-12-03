"""De-duplication: exact links, near-identical headlines, persistent state."""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from typing import Iterable, List

from .feeds import Item

_WORD = re.compile(r"\w+", re.UNICODE)


def normalize_title(title: str) -> str:
    """Lower-case, strip punctuation and collapse whitespace."""
    text = unicodedata.normalize("NFKC", title).casefold()
    return " ".join(_WORD.findall(text))


def is_near_duplicate(a: str, b: str, threshold: float = 0.88) -> bool:
    """True when two headlines are (almost) the same story."""
    norm_a, norm_b = normalize_title(a), normalize_title(b)
    if not norm_a or not norm_b:
        return False
    if norm_a == norm_b:
        return True
    return SequenceMatcher(None, norm_a, norm_b).ratio() >= threshold


class SeenStore:
    """Remembers which links and headlines were already published."""

    def __init__(self, path: str, max_entries: int = 5000) -> None:
        self.path = path
        self.max_entries = max_entries
        self.links: List[str] = []
        self.titles: List[str] = []
        self._link_set = set()
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"warning: ignoring unreadable state file {self.path}: {exc}", file=sys.stderr)
            return
        self.links = [str(value) for value in data.get("links", [])]
        self.titles = [str(value) for value in data.get("titles", [])]
        self._link_set = set(self.links)

    def has_link(self, link: str) -> bool:
        return link in self._link_set

    def recent_titles(self, count: int) -> List[str]:
        return self.titles[-count:]

    def add(self, item: Item) -> None:
        if item.link not in self._link_set:
            self.links.append(item.link)
            self._link_set.add(item.link)
        self.titles.append(normalize_title(item.title))

    def add_many(self, items: Iterable[Item]) -> None:
        for item in items:
            self.add(item)

    def save(self) -> None:
        self.links = self.links[-self.max_entries:]
        self.titles = self.titles[-self.max_entries:]
        self._link_set = set(self.links)
        temp_path = f"{self.path}.tmp"
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump({"links": self.links, "titles": self.titles}, handle, ensure_ascii=False, indent=2)
        os.replace(temp_path, self.path)


def select_new(
    items: Iterable[Item],
    store: SeenStore,
    threshold: float = 0.88,
    recent_window: int = 200,
) -> List[Item]:
    """Keep only items that were not seen before and are not duplicates of each other."""
    recent_titles = store.recent_titles(recent_window)
    fresh: List[Item] = []
    for item in items:
        if store.has_link(item.link):
            continue
        if any(is_near_duplicate(item.title, old, threshold) for old in recent_titles):
            continue
        if any(is_near_duplicate(item.title, other.title, threshold) for other in fresh):
            continue
        fresh.append(item)
    return fresh
