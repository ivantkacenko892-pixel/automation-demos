"""Similarity and clustering of headlines."""

from __future__ import annotations

import csv
import os
import re
import unicodedata
from collections import defaultdict
from difflib import SequenceMatcher
from typing import Dict, List, Sequence, Set

_WORD = re.compile(r"\w+", re.UNICODE)
STEM_LENGTH = 5  # crude language-independent "stemming": compare only the first letters of each word
MIN_WORD_LENGTH = 3  # very short words ("by", "the", "в", "на") carry no meaning


def normalize(text: str) -> str:
    """Lower-case, strip punctuation, collapse whitespace."""
    return " ".join(_WORD.findall(unicodedata.normalize("NFKC", text).casefold()))


def tokens(text: str) -> Set[str]:
    """Meaningful word stems of a headline."""
    return {word[:STEM_LENGTH] for word in normalize(text).split() if len(word) >= MIN_WORD_LENGTH}


def similarity(a: str, b: str) -> float:
    """A score from 0 (different) to 1 (the same story).

    It is the larger of two measures: the overlap of word stems (robust to word order and
    endings) and the character-level similarity of the normalized text (robust to typos).
    """
    norm_a, norm_b = normalize(a), normalize(b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0
    stems_a, stems_b = tokens(a), tokens(b)
    overlap = len(stems_a & stems_b) / len(stems_a | stems_b) if stems_a and stems_b else 0.0
    return max(overlap, SequenceMatcher(None, norm_a, norm_b).ratio())


def find_clusters(headlines: Sequence[str], threshold: float = 0.7) -> List[List[int]]:
    """Group headlines about the same story.

    Returns clusters of indices (only groups with two or more items), ordered by the first index.
    Grouping is transitive: if A~B and B~C then A, B and C end up in one cluster.
    An inverted index limits the comparisons to headlines that share at least one word stem.
    """
    count = len(headlines)
    parent = list(range(count))

    def find(item: int) -> int:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(first: int, second: int) -> None:
        root_a, root_b = find(first), find(second)
        if root_a != root_b:
            parent[max(root_a, root_b)] = min(root_a, root_b)

    stems = [tokens(headline) for headline in headlines]
    by_stem: Dict[str, List[int]] = defaultdict(list)
    by_text: Dict[str, List[int]] = defaultdict(list)
    for index, headline in enumerate(headlines):
        by_text[normalize(headline)].append(index)
        for stem in stems[index]:
            by_stem[stem].append(index)

    for text, same in by_text.items():
        if text:  # identical after normalization, even when the headline has no word stems
            for other in same[1:]:
                union(same[0], other)

    for index in range(count):
        candidates: Set[int] = set()
        for stem in stems[index]:
            candidates.update(other for other in by_stem[stem] if other > index)
        for other in candidates:
            if find(index) != find(other) and similarity(headlines[index], headlines[other]) >= threshold:
                union(index, other)

    groups: Dict[int, List[int]] = defaultdict(list)
    for index in range(count):
        groups[find(index)].append(index)
    return sorted((sorted(group) for group in groups.values() if len(group) > 1), key=lambda group: group[0])


def unique_headlines(headlines: Sequence[str], clusters: Sequence[Sequence[int]]) -> List[str]:
    """Keep the first headline of every cluster and all headlines that have no duplicates."""
    dropped = {index for cluster in clusters for index in cluster[1:]}
    return [headline for index, headline in enumerate(headlines) if index not in dropped]


def load_headlines(path: str) -> List[str]:
    """Read headlines from a text file (one per line, ``#`` comments) or a CSV with a ``title`` column."""
    if os.path.splitext(path)[1].lower() == ".csv":
        with open(path, "r", newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            column = next((name for name in ("title", "headline") if name in (reader.fieldnames or [])), None)
            if column is None:
                raise ValueError("the CSV file needs a 'title' (or 'headline') column")
            return [row[column].strip() for row in reader if (row.get(column) or "").strip()]
    with open(path, "r", encoding="utf-8-sig") as handle:
        lines = (line.strip() for line in handle)
        return [line for line in lines if line and not line.startswith("#")]
