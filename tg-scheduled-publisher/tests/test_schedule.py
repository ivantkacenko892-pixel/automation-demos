import os
import tempfile
import unittest
from datetime import datetime, timezone

from publisher.schedule import Post, due_posts, load_posts, make_post_id, parse_publish_at


def write_csv(folder, content, name="posts.csv", encoding="utf-8"):
    path = os.path.join(folder, name)
    with open(path, "w", encoding=encoding, newline="") as handle:
        handle.write(content)
    return path


class ParseTests(unittest.TestCase):
    def test_zulu_offset_and_naive(self):
        self.assertEqual(parse_publish_at("2025-01-01T09:00:00Z"), datetime(2025, 1, 1, 9, 0, tzinfo=timezone.utc))
        self.assertEqual(parse_publish_at("2025-01-01T18:30:00+01:00"), datetime(2025, 1, 1, 17, 30, tzinfo=timezone.utc))
        self.assertEqual(parse_publish_at("2025-01-01 09:00"), datetime(2025, 1, 1, 9, 0, tzinfo=timezone.utc))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            parse_publish_at("tomorrow")

    def test_post_id_is_stable_and_unique(self):
        self.assertEqual(make_post_id("2025-01-01", "Hello"), make_post_id("2025-01-01 ", " Hello"))
        self.assertNotEqual(make_post_id("2025-01-01", "Hello"), make_post_id("2025-01-01", "Hello!"))


class LoadPostsTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def test_valid_file_with_bom_and_blank_lines(self):
        path = write_csv(
            self.folder.name,
            'publish_at,text\n2025-01-01T09:00:00Z,"Hello, world"\n,\n2025-01-02T09:00:00Z,Second\n',
            encoding="utf-8-sig",
        )
        posts = load_posts(path)
        self.assertEqual([post.text for post in posts], ["Hello, world", "Second"])

    def test_missing_column(self):
        path = write_csv(self.folder.name, "when,text\n2025-01-01,Hi\n")
        with self.assertRaisesRegex(ValueError, "missing"):
            load_posts(path)

    def test_invalid_date_reports_line_number(self):
        path = write_csv(self.folder.name, "publish_at,text\nsoon,Hi\n")
        with self.assertRaisesRegex(ValueError, "line 2"):
            load_posts(path)

    def test_empty_text(self):
        path = write_csv(self.folder.name, "publish_at,text\n2025-01-01T09:00:00Z,\n")
        with self.assertRaisesRegex(ValueError, "empty"):
            load_posts(path)

    def test_text_too_long(self):
        path = write_csv(self.folder.name, "publish_at,text\n2025-01-01T09:00:00Z," + "x" * 5000 + "\n")
        with self.assertRaisesRegex(ValueError, "longer"):
            load_posts(path)


class DuePostsTests(unittest.TestCase):
    def test_selection_and_order(self):
        now = datetime(2025, 1, 10, 12, 0, tzinfo=timezone.utc)
        early = Post("a", datetime(2025, 1, 9, tzinfo=timezone.utc), "early")
        late = Post("b", datetime(2025, 1, 10, 11, tzinfo=timezone.utc), "late")
        future = Post("c", datetime(2025, 1, 11, tzinfo=timezone.utc), "future")
        done = Post("d", datetime(2025, 1, 1, tzinfo=timezone.utc), "done")
        result = due_posts([late, future, early, done], {"d"}, now)
        self.assertEqual([post.text for post in result], ["early", "late"])


if __name__ == "__main__":
    unittest.main()
