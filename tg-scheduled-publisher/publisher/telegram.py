"""Minimal Telegram Bot API client built on urllib."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Optional


class TelegramError(RuntimeError):
    """Raised when the Telegram API call fails."""


class TelegramClient:
    def __init__(
        self,
        token: str,
        chat_id: str,
        timeout: float = 15.0,
        api_base: str = "https://api.telegram.org",
    ) -> None:
        if not token or not chat_id:
            raise TelegramError("Both a bot token and a chat id are required")
        self._token = token
        self.chat_id = chat_id
        self.timeout = timeout
        self.api_base = api_base.rstrip("/")

    @classmethod
    def from_env(cls) -> "TelegramClient":
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
        if not token or not chat_id:
            raise TelegramError("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to send messages")
        return cls(token, chat_id)

    def send_message(self, text: str, parse_mode: Optional[str] = None) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"chat_id": self.chat_id, "text": text, "disable_web_page_preview": False}
        if parse_mode:
            payload["parse_mode"] = parse_mode
        url = f"{self.api_base}/bot{self._token}/sendMessage"
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise TelegramError(f"Telegram returned HTTP {exc.code}: {detail}") from None
        except urllib.error.URLError as exc:
            raise TelegramError(f"Network error: {exc.reason}") from None
        if not body.get("ok"):
            raise TelegramError(f"Telegram error: {body.get('description', 'unknown')}")
        return body["result"]


class DryRunClient:
    """Prints messages instead of sending them (the default mode)."""

    def send_message(self, text: str, parse_mode: Optional[str] = None) -> Dict[str, Any]:
        print("--- dry run: this post would be published ---")
        print(text)
        print("---------------------------------------------")
        return {}
