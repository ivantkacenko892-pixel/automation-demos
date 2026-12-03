import contextlib
import glob
import io
import os
import tempfile
import unittest
from datetime import datetime

from organizer.cli import main

NOW = datetime(2025, 1, 2, 3, 4, 5)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = self.folder.name
        for name in ("a.jpg", "b.pdf"):
            with open(os.path.join(self.root, name), "w", encoding="utf-8") as handle:
                handle.write("x")

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv, now=NOW)
        return code, out.getvalue(), err.getvalue()

    def test_dry_run_changes_nothing(self):
        code, out, _ = self.run_cli([self.root])
        self.assertEqual(code, 0)
        self.assertIn("Dry run: 2 file(s)", out)
        self.assertTrue(os.path.exists(os.path.join(self.root, "a.jpg")))
        self.assertEqual(glob.glob(os.path.join(self.root, ".organizer-log-*")), [])

    def test_apply_then_undo(self):
        code, out, _ = self.run_cli([self.root, "--apply"])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(os.path.join(self.root, "Images", "a.jpg")))
        (log,) = glob.glob(os.path.join(self.root, ".organizer-log-*"))
        self.assertIn("20250102-030405", log)

        code, out, _ = self.run_cli(["--undo", log])
        self.assertEqual(code, 0)
        self.assertIn("Restored 2", out)
        self.assertTrue(os.path.exists(os.path.join(self.root, "a.jpg")))

    def test_empty_folder(self):
        with tempfile.TemporaryDirectory() as empty:
            code, out, _ = self.run_cli([empty])
        self.assertEqual((code, out.strip()), (0, "Nothing to organise."))

    def test_errors(self):
        self.assertEqual(self.run_cli([os.path.join(self.root, "missing")])[0], 1)
        self.assertEqual(self.run_cli(["--undo", os.path.join(self.root, "no-log.json")])[0], 1)
        with self.assertRaises(SystemExit):  # no folder and no --undo
            self.run_cli([])


if __name__ == "__main__":
    unittest.main()
