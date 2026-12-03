import contextlib
import io
import json
import os
import tempfile
import unittest

from dupefinder.cli import main

SAMPLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "headlines.txt")


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_report_on_the_bundled_sample(self):
        code, out, _ = self.run_cli([SAMPLE])
        self.assertEqual(code, 0)
        self.assertIn("duplicate group(s)", out)
        self.assertIn("Group 1", out)

    def test_json_output(self):
        code, out, _ = self.run_cli([SAMPLE, "--json"])
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(data["total"], 11)
        self.assertTrue(all(len(group["indices"]) >= 2 for group in data["clusters"]))

    def test_unique_output_is_shorter(self):
        _, out, _ = self.run_cli([SAMPLE, "--unique"])
        self.assertLess(len(out.strip().splitlines()), 11)

    def test_bad_threshold_and_missing_file(self):
        self.assertEqual(self.run_cli([SAMPLE, "--threshold", "1.5"])[0], 1)
        self.assertEqual(self.run_cli([os.path.join(tempfile.gettempdir(), "no-such-file.txt")])[0], 1)


if __name__ == "__main__":
    unittest.main()
