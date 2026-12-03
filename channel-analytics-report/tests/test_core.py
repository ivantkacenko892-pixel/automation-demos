import os
import tempfile
import unittest
from datetime import date

from channelreport import load_metrics, render_markdown, summarize

CSV = """published_at,views,reactions,forwards,text
2025-01-06T09:00:00Z,100,10,5,Monday morning
2025-01-06T18:00:00Z,300,30,30,Monday evening | with a pipe
2025-01-07T09:00:00Z,200,0,0,Tuesday morning
2025-01-08T09:00:00Z,0,0,0,No views yet
"""


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, content, name="metrics.csv"):
        path = os.path.join(self.folder.name, name)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
        return path

    def test_load(self):
        posts = load_metrics(self.write(CSV))
        self.assertEqual(len(posts), 4)
        self.assertEqual(posts[1].reactions, 30)
        self.assertAlmostEqual(posts[1].engagement_rate, 0.2)
        self.assertEqual(posts[3].engagement_rate, 0.0)

    def test_utc_offset_shifts_hours(self):
        posts = load_metrics(self.write(CSV), utc_offset_hours=2)
        self.assertEqual(posts[0].published_at.hour, 11)

    def test_summary_numbers(self):
        summary = summarize(load_metrics(self.write(CSV)), top=2)
        self.assertEqual(summary["post_count"], 4)
        self.assertEqual(summary["total_views"], 600)
        self.assertEqual(summary["avg_views"], 150)
        self.assertEqual(summary["median_views"], 150)
        self.assertAlmostEqual(summary["avg_engagement_rate"], (0.15 + 0.2 + 0.0) / 3)  # the post without views is excluded
        self.assertEqual(summary["period_start"], date(2025, 1, 6))
        self.assertEqual(summary["period_end"], date(2025, 1, 8))

    def test_best_hours_and_weekdays(self):
        summary = summarize(load_metrics(self.write(CSV)))
        self.assertEqual(summary["best_hours"][0], (18, 300, 1))
        self.assertEqual(summary["best_hours"][1], (9, 100, 3))
        self.assertEqual([day for day, _, _ in summary["best_weekdays"]], [0, 1, 2])  # Monday 200, Tuesday 200, Wednesday 0

    def test_top_lists(self):
        summary = summarize(load_metrics(self.write(CSV)), top=2)
        self.assertEqual([post.views for post in summary["top_by_views"]], [300, 200])
        self.assertEqual(summary["top_by_engagement"][0].views, 300)
        self.assertEqual(len(summary["top_by_engagement"]), 2)

    def test_markdown_report(self):
        summary = summarize(load_metrics(self.write(CSV)))
        report = render_markdown(summary, title="Weekly report")
        self.assertTrue(report.startswith("# Weekly report"))
        for heading in ("## Key numbers", "## Best hours to post", "## Best days to post", "## Top posts by views"):
            self.assertIn(heading, report)
        self.assertIn("| Total views | 600 |", report)
        self.assertIn("11.7%", report)
        self.assertIn("18:00", report)
        self.assertIn("Monday evening \\| with a pipe", report)  # table cells are escaped

    def test_validation_errors(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            load_metrics(self.write("date,count\n2025-01-01,5\n"))
        with self.assertRaisesRegex(ValueError, "line 2"):
            load_metrics(self.write("published_at,views\nyesterday,5\n"))
        with self.assertRaisesRegex(ValueError, "whole number"):
            load_metrics(self.write("published_at,views\n2025-01-01T10:00:00Z,many\n"))
        with self.assertRaisesRegex(ValueError, "negative"):
            load_metrics(self.write("published_at,views\n2025-01-01T10:00:00Z,-3\n"))

    def test_thousand_separators_and_optional_columns(self):
        posts = load_metrics(self.write('published_at,views\n2025-01-01T10:00:00Z,"1,250"\n'))
        self.assertEqual(posts[0].views, 1250)
        self.assertEqual(posts[0].reactions, 0)

    def test_empty_input(self):
        with self.assertRaises(ValueError):
            summarize([])


if __name__ == "__main__":
    unittest.main()
