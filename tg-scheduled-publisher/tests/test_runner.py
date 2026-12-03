import os
import tempfile
import unittest
from datetime import datetime, timezone

from publisher.runner import publish_due
from publisher.schedule import Post
from publisher.state import SentStore

NOW = datetime(2025, 1, 10, 12, 0, tzinfo=timezone.utc)


class FakeClient:
    def __init__(self, fail_on=None):
        self.sent = []
        self.fail_on = fail_on

    def send_message(self, text, parse_mode=None):
        if text == self.fail_on:
            raise RuntimeError("network down")
        self.sent.append((text, parse_mode))
        return {}


def make_posts(count):
    return [Post(f"id{n}", datetime(2025, 1, 1 + n, tzinfo=timezone.utc), f"post {n}") for n in range(count)]


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.state_path = os.path.join(self.folder.name, "state.json")

    def test_publishes_due_posts_once(self):
        store, client = SentStore(self.state_path), FakeClient()
        first = publish_due(make_posts(3), store, client, NOW, delay_seconds=0)
        self.assertEqual(len(first), 3)
        again = publish_due(make_posts(3), SentStore(self.state_path), client, NOW, delay_seconds=0)
        self.assertEqual(again, [])
        self.assertEqual(len(client.sent), 3)

    def test_max_per_run(self):
        store, client = SentStore(self.state_path), FakeClient()
        publish_due(make_posts(4), store, client, NOW, max_per_run=2, delay_seconds=0)
        self.assertEqual(len(client.sent), 2)
        publish_due(make_posts(4), SentStore(self.state_path), client, NOW, max_per_run=2, delay_seconds=0)
        self.assertEqual(len(client.sent), 4)

    def test_dry_run_keeps_state_untouched(self):
        store, client = SentStore(self.state_path), FakeClient()
        publish_due(make_posts(2), store, client, NOW, delay_seconds=0, remember=False)
        self.assertFalse(os.path.exists(self.state_path))

    def test_failure_does_not_lose_progress(self):
        store, client = SentStore(self.state_path), FakeClient(fail_on="post 1")
        with self.assertRaises(RuntimeError):
            publish_due(make_posts(3), store, client, NOW, delay_seconds=0)
        self.assertEqual(SentStore(self.state_path).ids(), {"id0"})  # the first post was saved before the failure

    def test_pause_between_posts_and_parse_mode(self):
        pauses = []
        client = FakeClient()
        publish_due(make_posts(3), SentStore(self.state_path), client, NOW, delay_seconds=2.0, parse_mode="HTML", sleep=pauses.append)
        self.assertEqual(pauses, [2.0, 2.0])
        self.assertEqual({mode for _, mode in client.sent}, {"HTML"})


class StateTests(unittest.TestCase):
    def test_corrupt_state_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("oops")
            with self.assertRaises(ValueError):
                SentStore(path)


if __name__ == "__main__":
    unittest.main()
