"""Planning, applying and undoing file moves."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Set

CATEGORIES: Dict[str, Set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".heic"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".xls", ".xlsx", ".csv", ".ppt", ".pptx"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a"},
    "Video": {".mp4", ".mkv", ".mov", ".avi", ".webm"},
    "Code": {".py", ".js", ".ts", ".json", ".html", ".css", ".sh", ".ps1", ".yml", ".yaml"},
}
DEFAULT_CATEGORY = "Other"
LOG_PREFIX = ".organizer-log-"


@dataclass(frozen=True)
class Move:
    src: str
    dst: str


def category_for(filename: str, categories: Dict[str, Set[str]] = CATEGORIES) -> str:
    extension = os.path.splitext(filename)[1].lower()
    for name, extensions in categories.items():
        if extension in extensions:
            return name
    return DEFAULT_CATEGORY


def _unique_destination(path: str, taken: Set[str]) -> str:
    """Never overwrite: add ' (1)', ' (2)', ... until the name is free."""
    if path not in taken and not os.path.exists(path):
        return path
    base, extension = os.path.splitext(path)
    number = 1
    while True:
        candidate = f"{base} ({number}){extension}"
        if candidate not in taken and not os.path.exists(candidate):
            return candidate
        number += 1


def plan_moves(source: str, by: str = "type", categories: Dict[str, Set[str]] = CATEGORIES) -> List[Move]:
    """Describe what would be moved. Nothing is changed on disk.

    Only regular files directly inside ``source`` are considered; sub-folders, hidden files
    and symbolic links are left alone. ``by`` is ``"type"`` (by extension) or ``"date"`` (``YYYY-MM`` of the modification time).
    """
    if by not in ("type", "date"):
        raise ValueError("'by' must be 'type' or 'date'")
    if not os.path.isdir(source):
        raise ValueError(f"not a folder: {source}")
    moves: List[Move] = []
    taken: Set[str] = set()
    for name in sorted(os.listdir(source)):
        path = os.path.join(source, name)
        if name.startswith(".") or os.path.islink(path) or not os.path.isfile(path):
            continue
        if by == "type":
            folder = category_for(name, categories)
        else:
            folder = datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m")
        destination = _unique_destination(os.path.join(source, folder, name), taken)
        taken.add(destination)
        moves.append(Move(path, destination))
    return moves


def default_log_path(source: str, now: datetime) -> str:
    return os.path.join(source, f"{LOG_PREFIX}{now:%Y%m%d-%H%M%S}.json")


def apply_moves(moves: Iterable[Move], log_path: str) -> List[Move]:
    """Move the files and write an undo log (also when something fails half way)."""
    done: List[Move] = []
    try:
        for move in moves:
            os.makedirs(os.path.dirname(move.dst), exist_ok=True)
            shutil.move(move.src, move.dst)
            done.append(move)
    finally:
        if done:
            with open(log_path, "w", encoding="utf-8") as handle:
                json.dump({"moves": [{"src": m.src, "dst": m.dst} for m in done]}, handle, ensure_ascii=False, indent=2)
    return done


def undo(log_path: str) -> int:
    """Put the files back where they were. Returns the number of restored files.

    Files that no longer exist are skipped; nothing is ever overwritten
    (if the original name is taken again, the file is restored under a free name).
    """
    with open(log_path, "r", encoding="utf-8") as handle:
        entries = json.load(handle)["moves"]
    restored = 0
    for entry in reversed(entries):
        source, destination = entry["src"], entry["dst"]
        if not os.path.exists(destination):
            continue
        target = _unique_destination(source, set())
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.move(destination, target)
        restored += 1
        try:
            os.rmdir(os.path.dirname(destination))  # remove the category folder when it became empty
        except OSError:
            pass
    return restored
