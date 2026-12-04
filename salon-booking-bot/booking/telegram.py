"""Minimal Telegram Bot API client built on urllib (long polling, inline keyboards)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

from .flow import Incoming, Reply


class TelegramError(RuntimeError):
    """Raised when a Telegram API call fails. The message never contains the bot token."""


Transport = Callable[[str, Dict[str, Any], float], Dict[str, Any]]


def urllib_transport(url: str, payload: Dict[str, Any], timeout: float) -> Dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise TelegramError(f"Telegram returned HTTP {exc.code}: {detail}") from None
    except urllib.error.URLError as exc:
        raise TelegramError(f"Network error: {exc.reason}") from None
    except (TimeoutError, ValueError) as exc:
        raise TelegramError(f"Bad or missing answer from Telegram: {exc}") from None


class TelegramClient:
    def __init__(
        self,
        token: str,
        transport: Transport = urllib_transport,
        api_base: str = "https://api.telegram.org",
    ) -> None:
        if not token:
            raise TelegramError("A bot token is required")
        self._token = token
        self._transport = transport
        self.api_base = api_base.rstrip("/")

    @classmethod
    def from_env(cls) -> "TelegramClient":
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        if not token:
            raise TelegramError("Set TELEGRAM_BOT_TOKEN to run the bot (create one with @BotFather)")
        return cls(token)

    def _call(self, method: str, payload: Dict[str, Any], timeout: float = 15.0) -> Any:
        body = self._transport(f"{self.api_base}/bot{self._token}/{method}", payload, timeout)
        if not body.get("ok"):
            raise TelegramError(f"Telegram error: {body.get('description', 'unknown')}")
        return body.get("result")

    def get_updates(self, offset: Optional[int], poll_seconds: int = 25) -> List[Dict[str, Any]]:
        payload: Dict[str, Any] = {"timeout": poll_seconds, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            payload["offset"] = offset
        return self._call("getUpdates", payload, timeout=poll_seconds + 10) or []

    def send(self, chat_id: int, reply: Reply) -> None:
        payload: Dict[str, Any] = {"chat_id": chat_id, "text": reply.text}
        if reply.buttons:
            payload["reply_markup"] = {
                "inline_keyboard": [
                    [{"text": button.label, "callback_data": button.data} for button in row] for row in reply.buttons
                ]
            }
        self._call("sendMessage", payload)

    def answer_callback(self, callback_id: str) -> None:
        """Stops the loading spinner on the pressed button."""
        self._call("answerCallbackQuery", {"callback_query_id": callback_id})


def parse_update(update: Dict[str, Any]) -> Optional[Tuple[Incoming, Optional[str]]]:
    """Turn a Telegram update into ``(Incoming, callback id)``; None for anything the bot does not handle.

    Only private chats are served, so the bot stays silent if somebody adds it to a group.
    """
    try:
        message = update.get("message")
        if message and isinstance(message.get("text"), str):
            if message["chat"].get("type") != "private":
                return None
            name = (message.get("from") or {}).get("first_name", "")
            return Incoming(chat_id=message["chat"]["id"], text=message["text"], name=name), None
        query = update.get("callback_query")
        if query and query.get("data") and query.get("message"):
            if query["message"]["chat"].get("type") != "private":
                return None
            name = (query.get("from") or {}).get("first_name", "")
            return Incoming(chat_id=query["message"]["chat"]["id"], data=query["data"], name=name), query.get("id")
    except (KeyError, TypeError, AttributeError):
        return None
    return None
