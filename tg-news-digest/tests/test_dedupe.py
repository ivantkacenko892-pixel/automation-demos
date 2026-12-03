import os
import tempfile
import unittest

from digest.dedupe import SeenStore, is_near_duplicate, normalize_title, select_new
from digest.feeds import Item


def make_item(title, link):
    return Item(title=title, link=link, source="test")


class NormalizeTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_title("  Hello,   WORLD!! "), "hello world")

    def test_cyrillic(self):
        self.assertEqual(normalize_title("Новини: Київ!"), "новини київ")


class NearDuplicateTests(unittest.TestCase):
    def test_same_after_normalization(self):
        self.assertTrue(is_near_duplicate("Big news today!", "big NEWS today"))

    def test_small_difference(self):
        self.assertTrue(
            is_near_duplicate(
                "Government announces new tax rules for small businesses",
                "Government announces new tax rules for small business",
            )
        )

    def test_different_stories(self):
        self.assertFalse(is_near_duplicate("Weather in Berlin", "Football results from Munich"))

    def test_empty_titles(self):
        self.assertFalse(is_near_duplicate("", "anything"))


class SeenStoreTests(unittest.TestCase):
    def test_persistence_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            store = SeenStore(path)
            store.add(make_item("First story", "https://example.com/1"))
            store.save()
            reloaded = SeenStore(path)
            self.assertTrue(reloaded.has_link("https://example.com/1"))
            self.assertEqual(reloaded.recent_titles(5), ["first story"])

    def test_corrupt_state_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "state.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            self.assertFalse(SeenStore(path).has_link("x"))

    def test_trimming(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SeenStore(os.path.join(folder, "state.json"), max_entries=2)
            for number in range(5):
                store.add(make_item(f"Story {number}", f"https://example.com/{number}"))
            store.save()
            self.assertEqual(store.links, ["https://example.com/3", "https://example.com/4"])


class SelectNewTests(unittest.TestCase):
    def test_filters_seen_links_and_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SeenStore(os.path.join(folder, "state.json"))
            store.add(make_item("Old story", "https://example.com/old"))
            items = [
                make_item("Old story", "https://example.com/old"),
                make_item("Fresh story about energy prices", "https://example.com/a"),
                make_item("Fresh story about energy prices!", "https://example.com/b"),
                make_item("Another topic entirely", "https://example.com/c"),
            ]
            fresh = select_new(items, store)
            self.assertEqual([item.link for item in fresh], ["https://example.com/a", "https://example.com/c"])


if __name__ == "__main__":
    unittest.main()
