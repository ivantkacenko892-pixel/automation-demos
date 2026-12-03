import unittest

from digest.feeds import Item
from digest.format import format_digest, format_item


def make_item(title, link="https://example.com/x", source="Src"):
    return Item(title=title, link=link, source=source)


class FormatTests(unittest.TestCase):
    def test_html_is_escaped(self):
        line = format_item(make_item("<b>Tom & Jerry</b>", link="https://e.com/?a=1&b=2"), 1)
        self.assertIn("&lt;b&gt;Tom &amp; Jerry&lt;/b&gt;", line)
        self.assertIn('href="https://e.com/?a=1&amp;b=2"', line)

    def test_apostrophes_and_quotes_stay_readable(self):
        # Telegram guarantees only &lt; &gt; &amp; &quot; - a title like "Modi's" must not become "&#x27;"
        line = format_item(make_item("Modi's bills \"expand\" parliament", source="Reuters' feed"), 1)
        self.assertIn("Modi's bills \"expand\" parliament", line)
        self.assertIn("(Reuters' feed)", line)
        self.assertNotIn("&#x27;", line)
        self.assertNotIn("&quot;", line)

    def test_quotes_in_links_are_percent_encoded(self):
        line = format_item(make_item("Story", link="https://e.com/it's?q=\"x\"&a=1"), 1)
        self.assertIn('href="https://e.com/it%27s?q=%22x%22&amp;a=1"', line)

    def test_empty_digest(self):
        self.assertEqual(format_digest([]), [])

    def test_single_message_has_header_and_numbering(self):
        messages = format_digest([make_item("One"), make_item("Two")], title="Daily")
        self.assertEqual(len(messages), 1)
        self.assertTrue(messages[0].startswith("<b>Daily</b>"))
        self.assertIn("1. <a", messages[0])
        self.assertIn("2. <a", messages[0])

    def test_respects_max_items(self):
        items = [make_item(f"Story {n}") for n in range(20)]
        message = format_digest(items, max_items=3)[0]
        self.assertIn("3. <a", message)
        self.assertNotIn("4. <a", message)

    def test_long_digest_is_split(self):
        items = [make_item("x" * 200, link=f"https://example.com/{n}") for n in range(40)]
        messages = format_digest(items, max_items=40, limit=1000)
        self.assertGreater(len(messages), 1)
        self.assertTrue(all(len(message) <= 1000 for message in messages))

    def test_very_long_title_is_truncated(self):
        line = format_item(make_item("y" * 1000), 1)
        self.assertLess(len(line), 500)


if __name__ == "__main__":
    unittest.main()
