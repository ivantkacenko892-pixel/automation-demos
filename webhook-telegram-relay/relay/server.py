"""The HTTP server that accepts webhooks."""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Optional

from .signature import verify
from .template import has_content, render

MAX_BODY_BYTES = 64 * 1024
WEBHOOK_PATH = "/webhook"
Sender = Callable[[str, Optional[str]], object]


def create_server(
    host: str,
    port: int,
    secret: str,
    template: str,
    sender: Sender,
    parse_mode: Optional[str] = "HTML",
    max_body: int = MAX_BODY_BYTES,
    log: Optional[Callable[[str], None]] = None,
) -> ThreadingHTTPServer:
    """Build (but do not start) the server. ``sender(text, parse_mode)`` delivers the message."""
    if not secret:
        raise ValueError("A shared secret is required")
    write_log = log or (lambda message: print(message, file=sys.stderr))

    class Handler(BaseHTTPRequestHandler):
        server_version = "webhook-relay/0.1"

        def log_message(self, format, *args):  # noqa: A002 - signature required by the base class
            write_log(f"{self.address_string()} {format % args}")

        def _reply(self, status: int, payload: dict) -> None:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)

        def _discard(self, length: int, cap: int = 1024 * 1024) -> None:
            """Read (and drop) a limited part of an unwanted body so the client can still read our reply.

            Closing a socket with unread data may reset the connection on some systems before the
            client sees the response. The cap keeps a huge declared length from costing us anything.
            """
            remaining = min(length, cap)
            while remaining > 0:
                chunk = self.rfile.read(min(remaining, 65536))
                if not chunk:
                    break
                remaining -= len(chunk)

        def do_GET(self) -> None:
            if self.path == "/healthz":
                self._reply(200, {"status": "ok"})
            else:
                self._reply(404, {"error": "not found"})

        def do_POST(self) -> None:
            if self.path != WEBHOOK_PATH:
                self._reply(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._reply(411, {"error": "Content-Length is required"})
                return
            if length <= 0:
                self._reply(400, {"error": "empty body"})
                return
            if length > max_body:
                self._discard(length)
                self._reply(413, {"error": "payload too large"})
                return

            body = self.rfile.read(length)
            if not verify(secret, body, self.headers.get("X-Signature", "")):
                self._reply(401, {"error": "invalid signature"})
                return
            try:
                payload = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._reply(400, {"error": "body must be valid JSON"})
                return
            if not isinstance(payload, dict):
                self._reply(400, {"error": "JSON object expected"})
                return

            text = render(template, payload)
            if not text.strip() or not has_content(template, payload):
                self._reply(422, {"error": "the template produced an empty message"})
                return
            try:
                sender(text, parse_mode)
            except Exception as exc:  # the caller gets a generic error, details go to the log
                write_log(f"delivery failed: {exc}")
                self._reply(502, {"error": "delivery failed"})
                return
            self._reply(200, {"status": "sent"})

    return ThreadingHTTPServer((host, port), Handler)
