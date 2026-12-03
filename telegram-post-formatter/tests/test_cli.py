import contextlib
import io
import json
import os
import tempfile
import unittest

from tgformat.cli import main


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_file_input_plain_output(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "post.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("**Hello** #news")
            code, out, _ = self.run_cli([path])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "<b>Hello</b> #news")

    def test_json_output_and_extra_hashtag(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "post.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("Text #a")
            code, out, _ = self.run_cli([path, "--json", "--hashtag", "b"])
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(data["messages"], ["Text #a\n\n#b"])
        self.assertEqual(data["hashtags"], ["#a"])

    def test_long_post_is_labelled(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "post.md")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("\n\n".join(["word " * 20] * 5))
            code, out, _ = self.run_cli([path, "--limit", "150"])
        self.assertEqual(code, 0)
        self.assertIn("message 1/", out)

    def test_missing_file(self):
        code, _, err = self.run_cli(["definitely-missing.md"])
        self.assertEqual(code, 1)
        self.assertIn("error", err)


if __name__ == "__main__":
    unittest.main()
