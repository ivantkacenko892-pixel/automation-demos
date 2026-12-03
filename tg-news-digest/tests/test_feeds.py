import unittest
from datetime import timezone

from digest.feeds import parse_date, parse_feed

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Example RSS</title>
<item><title>First &amp; best</title><link>https://example.com/1</link>
<pubDate>Fri, 10 Jan 2025 10:00:00 +0000</pubDate><description>Hello</description></item>
<item><title>Second</title><link>https://example.com/2</link></item>
<item><title></title><link>https://example.com/no-title</link></item>
</channel></rss>"""

ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Example Atom</title>
<entry><title>Atom entry</title>
<link rel="self" href="https://example.com/self"/>
<link rel="alternate" href="https://example.com/a"/>
<updated>2025-01-10T09:30:00Z</updated><summary>Summary</summary></entry></feed>"""


class ParseFeedTests(unittest.TestCase):
    def test_rss_items(self):
        items = parse_feed(RSS)
        self.assertEqual(len(items), 2)  # the item without a title is skipped
        self.assertEqual(items[0].title, "First & best")
        self.assertEqual(items[0].source, "Example RSS")
        self.assertEqual(items[0].summary, "Hello")
        self.assertEqual(items[0].published.tzinfo, timezone.utc)
        self.assertEqual(items[0].published.hour, 10)
        self.assertIsNone(items[1].published)

    def test_atom_entries_prefer_alternate_link(self):
        items = parse_feed(ATOM)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].link, "https://example.com/a")
        self.assertEqual((items[0].published.hour, items[0].published.minute), (9, 30))

    def test_explicit_source_overrides_feed_title(self):
        self.assertEqual(parse_feed(RSS, source="My source")[0].source, "My source")

    def test_accepts_bytes(self):
        self.assertEqual(len(parse_feed(RSS.encode("utf-8"))), 2)

    def test_unsupported_format(self):
        with self.assertRaises(ValueError):
            parse_feed("<html><body/></html>")


class ParseDateTests(unittest.TestCase):
    def test_invalid_and_empty(self):
        self.assertIsNone(parse_date(""))
        self.assertIsNone(parse_date("not a date"))

    def test_naive_iso_is_utc(self):
        parsed = parse_date("2025-01-10T09:30:00")
        self.assertEqual(parsed.tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()
