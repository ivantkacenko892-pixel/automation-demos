"""Offline demo: starts the relay on a free local port and sends it two webhooks.

One webhook is signed correctly, the other one is forged. Nothing leaves your computer.

    python examples/demo.py
"""

import json
import os
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from relay.server import create_server  # noqa: E402
from relay.signature import sign  # noqa: E402

SECRET = "demo-secret"


def show_message(text, parse_mode):
    print(f"  [Telegram would receive, parse_mode={parse_mode}]")
    for line in text.splitlines():
        print(f"    {line}")


def send(base_url, body, signature):
    headers = {"Content-Type": "application/json", "X-Signature": signature}
    request = urllib.request.Request(base_url + "/webhook", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def main() -> int:
    template = "<b>{{ title }}</b>\n{{ message }}"
    server = create_server("127.0.0.1", 0, SECRET, template, show_message, log=lambda message: None)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"

    body = json.dumps({"title": "Deploy finished", "message": "main -> production & checks <ok>"}).encode("utf-8")

    print("1) a correctly signed webhook")
    status, reply = send(base_url, body, sign(SECRET, body))
    print(f"  HTTP {status} {reply}")

    print("\n2) the same webhook with a forged signature")
    status, reply = send(base_url, body, "sha256=" + "0" * 64)
    print(f"  HTTP {status} {reply}")

    server.shutdown()
    server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
