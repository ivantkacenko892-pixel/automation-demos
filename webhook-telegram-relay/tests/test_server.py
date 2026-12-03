import json
import threading
import unittest
import urllib.error
import urllib.request

from relay.server import create_server
from relay.signature import sign

SECRET = "s3cret"
TEMPLATE = "<b>{{ title }}</b>\n{{ message }}"


class RecordingSender:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def __call__(self, text, parse_mode):
        if self.fail:
            raise RuntimeError("telegram is down")
        self.calls.append((text, parse_mode))


class ServerTests(unittest.TestCase):
    def start(self, sender, **kwargs):
        server = create_server("127.0.0.1", 0, SECRET, TEMPLATE, sender, log=lambda message: None, **kwargs)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()

        def stop():
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        self.addCleanup(stop)
        return f"http://127.0.0.1:{server.server_address[1]}"

    @staticmethod
    def request(url, method="GET", body=None, signature=None):
        headers = {"Content-Type": "application/json"}
        if signature is not None:
            headers["X-Signature"] = signature
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def signed_post(self, base, payload):
        body = json.dumps(payload).encode("utf-8")
        return self.request(base + "/webhook", "POST", body, sign(SECRET, body))

    def test_valid_webhook_is_delivered(self):
        sender = RecordingSender()
        base = self.start(sender)
        status, reply = self.signed_post(base, {"title": "Build passed", "message": "main & release"})
        self.assertEqual((status, reply), (200, {"status": "sent"}))
        self.assertEqual(sender.calls, [("<b>Build passed</b>\nmain &amp; release", "HTML")])

    def test_invalid_signature_is_rejected(self):
        sender = RecordingSender()
        base = self.start(sender)
        body = json.dumps({"title": "x"}).encode("utf-8")
        status, _ = self.request(base + "/webhook", "POST", body, "sha256=wrong")
        self.assertEqual(status, 401)
        status, _ = self.request(base + "/webhook", "POST", body)  # no header at all
        self.assertEqual(status, 401)
        self.assertEqual(sender.calls, [])

    def test_bad_json_and_non_object(self):
        base = self.start(RecordingSender())
        body = b"not json"
        self.assertEqual(self.request(base + "/webhook", "POST", body, sign(SECRET, body))[0], 400)
        body = b"[1, 2, 3]"
        self.assertEqual(self.request(base + "/webhook", "POST", body, sign(SECRET, body))[0], 400)

    def test_empty_render_is_rejected(self):
        sender = RecordingSender()
        base = self.start(sender)
        server_status, _ = self.signed_post(base, {"unrelated": 1})
        self.assertEqual(server_status, 422)  # the template needs title/message
        self.assertEqual(sender.calls, [])

    def test_delivery_failure_gives_502(self):
        base = self.start(RecordingSender(fail=True))
        status, reply = self.signed_post(base, {"title": "x", "message": "y"})
        self.assertEqual(status, 502)
        self.assertNotIn("telegram is down", json.dumps(reply))  # internal details are not leaked

    def test_large_body_is_rejected_before_reading(self):
        base = self.start(RecordingSender(), max_body=100)
        status, _ = self.request(base + "/webhook", "POST", b"x" * 200, "sha256=anything")
        self.assertEqual(status, 413)

    def test_health_and_unknown_paths(self):
        base = self.start(RecordingSender())
        self.assertEqual(self.request(base + "/healthz"), (200, {"status": "ok"}))
        self.assertEqual(self.request(base + "/nope")[0], 404)
        self.assertEqual(self.request(base + "/other", "POST", b"{}", "x")[0], 404)

    def test_secret_is_required(self):
        with self.assertRaises(ValueError):
            create_server("127.0.0.1", 0, "", TEMPLATE, RecordingSender())


if __name__ == "__main__":
    unittest.main()
