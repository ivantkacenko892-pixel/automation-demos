import contextlib
import io
import os
import tempfile
import unittest

from channelreport.cli import main

SAMPLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "metrics.csv")


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_prints_report(self):
        code, out, _ = self.run_cli([SAMPLE, "--title", "March", "--top", "3"])
        self.assertEqual(code, 0)
        self.assertIn("# March", out)
        self.assertIn("Posts analysed: 20", out)

    def test_writes_file_with_offset(self):
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "report.md")
            code, out, _ = self.run_cli([SAMPLE, "-o", target, "--utc-offset", "1"])
            self.assertEqual(code, 0)
            self.assertIn("20 posts", out)
            with open(target, encoding="utf-8") as handle:
                self.assertIn("UTC+1", handle.read())

    def test_errors(self):
        self.assertEqual(self.run_cli(["no-such-file.csv"])[0], 1)
        self.assertEqual(self.run_cli([SAMPLE, "--top", "0"])[0], 1)


if __name__ == "__main__":
    unittest.main()
