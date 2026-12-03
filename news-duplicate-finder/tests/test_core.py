import os
import tempfile
import unittest

from dupefinder import find_clusters, similarity, unique_headlines
from dupefinder.core import load_headlines, normalize, tokens


class SimilarityTests(unittest.TestCase):
    def test_identical_and_formatting_differences(self):
        self.assertEqual(similarity("Big News Today!", "big news today"), 1.0)

    def test_word_order_and_endings(self):
        score = similarity(
            "Government announces new tax rules for small businesses",
            "New tax rules for small businesses announced by the government",
        )
        self.assertGreaterEqual(score, 0.7)

    def test_typo(self):
        self.assertGreaterEqual(similarity("Football club wins the regional cup", "Footbal club wins the regional cup"), 0.9)

    def test_unrelated(self):
        self.assertLess(similarity("Heavy rain expected this weekend", "Museum extends opening hours"), 0.5)

    def test_empty(self):
        self.assertEqual(similarity("", "something"), 0.0)
        self.assertEqual(similarity("!!!", "???"), 0.0)

    def test_cyrillic(self):
        self.assertGreaterEqual(
            similarity("У Києві оголосили нові правила руху транспорту", "Нові правила руху транспорту оголосили у Києві"),
            0.7,
        )


class HelpersTests(unittest.TestCase):
    def test_normalize_and_tokens(self):
        self.assertEqual(normalize("  Hello,  WORLD! "), "hello world")
        self.assertEqual(tokens("The government announced it"), {"the", "gover", "annou"})


class ClusterTests(unittest.TestCase):
    HEADLINES = [
        "Heavy rain expected in the capital this weekend",
        "Local football club wins the regional cup",
        "Weekend forecast: heavy rain in the capital",
        "Museum extends opening hours for the holiday season",
        "Heavy rain in the capital expected on the weekend",
        "Local football club wins regional cup",
    ]

    def test_groups(self):
        self.assertEqual(find_clusters(self.HEADLINES), [[0, 2, 4], [1, 5]])

    def test_no_duplicates(self):
        self.assertEqual(find_clusters(["Alpha story about tea", "Completely different news about cars"]), [])

    def test_empty_list(self):
        self.assertEqual(find_clusters([]), [])

    def test_identical_short_headlines_without_stems(self):
        self.assertEqual(find_clusters(["ab", "AB!", "cd"]), [[0, 1]])

    def test_threshold_changes_the_result(self):
        pair = ["Heavy rain in the capital", "Rain in the capital"]
        self.assertEqual(find_clusters(pair, threshold=0.5), [[0, 1]])
        self.assertEqual(find_clusters(pair, threshold=1.0), [])

    def test_unique_headlines_keeps_the_first(self):
        clusters = find_clusters(self.HEADLINES)
        self.assertEqual(
            unique_headlines(self.HEADLINES, clusters),
            [self.HEADLINES[0], self.HEADLINES[1], self.HEADLINES[3]],
        )


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, name, content):
        path = os.path.join(self.folder.name, name)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
        return path

    def test_text_file_skips_comments_and_blank_lines(self):
        path = self.write("h.txt", "# comment\nFirst\n\n  Second  \n")
        self.assertEqual(load_headlines(path), ["First", "Second"])

    def test_csv_with_title_column(self):
        path = self.write("h.csv", "id,title\n1,First\n2,\n3,Third\n")
        self.assertEqual(load_headlines(path), ["First", "Third"])

    def test_csv_without_title_column(self):
        path = self.write("h.csv", "id,name\n1,First\n")
        with self.assertRaises(ValueError):
            load_headlines(path)


if __name__ == "__main__":
    unittest.main()
