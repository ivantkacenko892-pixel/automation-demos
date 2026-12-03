import os
import tempfile
import time
import unittest
from datetime import datetime

from organizer import Move, apply_moves, category_for, plan_moves, undo


class CategoryTests(unittest.TestCase):
    def test_known_and_unknown(self):
        self.assertEqual(category_for("photo.JPG"), "Images")
        self.assertEqual(category_for("report.pdf"), "Documents")
        self.assertEqual(category_for("archive.tar"), "Archives")
        self.assertEqual(category_for("mystery.xyz"), "Other")
        self.assertEqual(category_for("noextension"), "Other")


class FolderTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = self.folder.name

    def touch(self, relative, content="x"):
        path = os.path.join(self.root, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
        return path

    def exists(self, relative):
        return os.path.exists(os.path.join(self.root, relative))


class PlanTests(FolderTestCase):
    def test_plan_by_type_ignores_hidden_files_and_folders(self):
        self.touch("a.jpg")
        self.touch("b.pdf")
        self.touch(".hidden.txt")
        self.touch("sub/inner.png")
        moves = plan_moves(self.root)
        names = {(os.path.basename(m.src), os.path.basename(os.path.dirname(m.dst))) for m in moves}
        self.assertEqual(names, {("a.jpg", "Images"), ("b.pdf", "Documents")})

    def test_plan_does_not_touch_the_disk(self):
        self.touch("a.jpg")
        plan_moves(self.root)
        self.assertTrue(self.exists("a.jpg"))
        self.assertFalse(self.exists("Images"))

    def test_plan_by_date_uses_modification_time(self):
        path = self.touch("old.txt")
        timestamp = time.mktime(datetime(2020, 5, 17, 12, 0).timetuple())
        os.utime(path, (timestamp, timestamp))
        (move,) = plan_moves(self.root, by="date")
        self.assertEqual(os.path.basename(os.path.dirname(move.dst)), "2020-05")

    def test_name_collisions_never_overwrite(self):
        self.touch("photo.jpg", "new")
        self.touch("Images/photo.jpg", "already there")
        self.touch("Images/photo (1).jpg", "also there")
        (move,) = plan_moves(self.root)
        self.assertTrue(move.dst.endswith("photo (2).jpg"))

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            plan_moves(self.root, by="size")
        with self.assertRaises(ValueError):
            plan_moves(os.path.join(self.root, "missing"))


class ApplyUndoTests(FolderTestCase):
    def test_apply_and_undo_roundtrip(self):
        self.touch("a.jpg", "image")
        self.touch("b.pdf", "doc")
        log = os.path.join(self.root, "undo.json")
        done = apply_moves(plan_moves(self.root), log)
        self.assertEqual(len(done), 2)
        self.assertTrue(self.exists("Images/a.jpg"))
        self.assertFalse(self.exists("a.jpg"))

        self.assertEqual(undo(log), 2)
        self.assertTrue(self.exists("a.jpg"))
        self.assertTrue(self.exists("b.pdf"))
        self.assertFalse(self.exists("Images"))  # the empty category folder is removed
        with open(os.path.join(self.root, "a.jpg"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "image")

    def test_undo_never_overwrites_a_new_file(self):
        self.touch("a.jpg", "original")
        log = os.path.join(self.root, "undo.json")
        apply_moves(plan_moves(self.root), log)
        self.touch("a.jpg", "a different file created later")
        undo(log)
        with open(os.path.join(self.root, "a.jpg"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "a different file created later")
        self.assertTrue(self.exists("a (1).jpg"))

    def test_undo_skips_files_that_are_gone(self):
        self.touch("a.jpg")
        log = os.path.join(self.root, "undo.json")
        apply_moves(plan_moves(self.root), log)
        os.remove(os.path.join(self.root, "Images", "a.jpg"))
        self.assertEqual(undo(log), 0)

    def test_log_is_written_even_if_a_move_fails(self):
        self.touch("a.jpg")
        missing = Move(os.path.join(self.root, "ghost.jpg"), os.path.join(self.root, "Images", "ghost.jpg"))
        good = plan_moves(self.root)[0]
        log = os.path.join(self.root, "undo.json")
        with self.assertRaises(OSError):
            apply_moves([good, missing], log)
        self.assertTrue(os.path.exists(log))
        self.assertEqual(undo(log), 1)


if __name__ == "__main__":
    unittest.main()
