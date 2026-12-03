import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from digest.cli import build_parser, collect_items, filter_keywords, filter_recent, load_config, run
from digest.feeds import Item

NOW = datetime(2025, 1, 10, 12, 0, tzinfo=timezone.utc)

RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>Feed</title>
<item><title>Energy prices rise sharply in Europe</title><link>https://example.com/1</link>
<pubDate>Fri, 10 Jan 2025 10:00:00 +0000</pubDate></item>
<item><title>Energy prices rise sharply in Europe!</title><link>https://example.com/2</link>
<pubDate>Fri, 10 Jan 2025 09:00:00 +0000</pubDate></item>
<item><title>New Telegram features announced</title><link>https://example.com/3</link>
<pubDate>Fri, 10 Jan 2025 08:00:00 +0000</pubDate></item>
<item><title>Very old news</title><link>https://example.com/4</link>
<pubDate>Mon, 01 Jan 2024 08:00:00 +0000</pubDate></item>
</channel></rss>"""


class FakeClient:
    def __init__(self):
        self.messages = []

    def send_message(self, text, parse_mode="HTML"):
        self.messages.append(text)
        return {}


def fake_fetch(url):
    if "broken" in url:
        raise OSError("boom")
    return RSS


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.config_path = os.path.join(self.folder.name, "feeds.json")
        self.state_path = os.path.join(self.folder.name, "state.json")
        with open(self.config_path, "w", encoding="utf-8") as handle:
            json.dump(
                {"feeds": [{"name": "A", "url": "https://a.example/rss"}, {"name": "B", "url": "https://broken.example/rss"}]},
                handle,
            )

    def args(self, *extra):
        return build_parser().parse_args(["--config", self.config_path, "--state", self.state_path, *extra])

    def silent_run(self, args, client):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return run(args, fetch=fake_fetch, client=client, now=NOW)

    def test_dry_run_does_not_touch_state(self):
        client = FakeClient()
        self.assertEqual(self.silent_run(self.args(), client), 0)
        self.assertEqual(len(client.messages), 1)
        self.assertFalse(os.path.exists(self.state_path))

    def test_send_filters_duplicates_old_items_and_remembers(self):
        client = FakeClient()
        self.silent_run(self.args("--send"), client)
        message = client.messages[0]
        self.assertIn("example.com/1", message)
        self.assertNotIn("example.com/2", message)  # near duplicate of the first story
        self.assertNotIn("example.com/4", message)  # older than 48 hours
        self.assertTrue(os.path.exists(self.state_path))

        second_client = FakeClient()
        self.silent_run(self.args("--send"), second_client)
        self.assertEqual(second_client.messages, [])  # everything was already published

    def test_keyword_filter(self):
        client = FakeClient()
        self.silent_run(self.args("--keyword", "telegram"), client)
        self.assertIn("example.com/3", client.messages[0])
        self.assertNotIn("example.com/1", client.messages[0])


class HelperTests(unittest.TestCase):
    def test_load_config_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bad.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"feeds": []}, handle)
            with self.assertRaises(ValueError):
                load_config(path)

    def test_collect_items_survives_a_broken_feed(self):
        feeds = [{"url": "https://broken.example/rss"}, {"url": "https://ok.example/rss", "name": "OK"}]
        with contextlib.redirect_stderr(io.StringIO()):
            items = collect_items(feeds, fake_fetch)
        self.assertEqual(len(items), 4)

    def test_filters(self):
        old = Item("Old", "l1", "s", published=datetime(2024, 1, 1, tzinfo=timezone.utc))
        undated = Item("Undated", "l2", "s")
        self.assertEqual(filter_recent([old, undated], 24, NOW), [undated])
        self.assertEqual(filter_keywords([old, undated], ["undated"]), [undated])
        self.assertEqual(len(filter_keywords([old, undated], [])), 2)


if __name__ == "__main__":
    unittest.main()
