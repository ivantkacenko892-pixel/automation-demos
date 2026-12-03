import contextlib
import io
import os
import tempfile
import unittest
from datetime import datetime, timezone

from publisher.cli import build_parser, main, run_once

NOW = datetime(2025, 6, 1, 12, 0, tzinfo=timezone.utc)

CSV = (
    "publish_at,text\n"
    "2025-01-01T09:00:00Z,First\n"
    "2025-01-02T09:00:00Z,Second\n"
    "2099-01-01T09:00:00Z,Future\n"
)


class FakeClient:
    def __init__(self):
        self.sent = []

    def send_message(self, text, parse_mode=None):
        self.sent.append(text)
        return {}


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.posts_path = os.path.join(self.folder.name, "posts.csv")
        self.state_path = os.path.join(self.folder.name, "state.json")
        with open(self.posts_path, "w", encoding="utf-8") as handle:
            handle.write(CSV)

    def args(self, *extra):
        return build_parser().parse_args(["--posts", self.posts_path, "--state", self.state_path, *extra])

    def quiet(self, function, *args, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            result = function(*args, **kwargs)
        return result, out.getvalue()

    def test_dry_run_publishes_nothing(self):
        client = FakeClient()
        _, output = self.quiet(run_once, self.args(), client=client, now=NOW)
        self.assertIn("Would publish 2 post(s)", output)
        self.assertFalse(os.path.exists(self.state_path))

    def test_send_then_nothing_left(self):
        client = FakeClient()
        self.quiet(run_once, self.args("--send"), client=client, now=NOW, sleep=lambda seconds: None)
        self.assertEqual(client.sent, ["First", "Second"])
        _, output = self.quiet(run_once, self.args("--send"), client=client, now=NOW, sleep=lambda seconds: None)
        self.assertIn("Published 0 post(s)", output)
        self.assertEqual(len(client.sent), 2)

    def test_main_reports_errors(self):
        missing = os.path.join(self.folder.name, "nope.csv")
        code, _ = self.quiet(main, ["--posts", missing, "--state", self.state_path])
        self.assertEqual(code, 1)

    def test_main_dry_run_succeeds(self):
        code, output = self.quiet(main, ["--posts", self.posts_path, "--state", self.state_path])
        self.assertEqual(code, 0)
        self.assertIn("First", output)


if __name__ == "__main__":
    unittest.main()
