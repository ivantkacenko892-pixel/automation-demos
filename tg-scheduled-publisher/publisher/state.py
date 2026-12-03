"""Remembers which posts were already published."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from typing import Dict, Set


class SentStore:
    def __init__(self, path: str) -> None:
        self.path = path
        self._sent: Dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            self._sent = {str(key): str(value) for key, value in data.get("sent", {}).items()}
        except (OSError, json.JSONDecodeError, AttributeError) as exc:
            # Refusing to continue is safer than silently re-posting everything.
            raise ValueError(f"the state file {self.path} is unreadable: {exc}") from None

    def ids(self) -> Set[str]:
        return set(self._sent)

    def has(self, post_id: str) -> bool:
        return post_id in self._sent

    def mark(self, post_id: str, when: datetime) -> None:
        self._sent[post_id] = when.isoformat()

    def save(self) -> None:
        temp_path = f"{self.path}.tmp"
        with open(temp_path, "w", encoding="utf-8") as handle:
            json.dump({"sent": self._sent}, handle, ensure_ascii=False, indent=2)
        os.replace(temp_path, self.path)
