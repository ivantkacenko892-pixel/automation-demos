"""Offline demo: sorts a throw-away folder, shows the result and undoes it.

Everything happens in a temporary folder that is deleted at the end.

    python examples/demo.py
"""

import os
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from organizer.cli import main as organizer  # noqa: E402

FILES = ["holiday.jpg", "invoice.pdf", "setup.zip", "song.mp3", "notes.xyz", "photo.png"]


def listing(folder):
    lines = []
    for root, folders, files in os.walk(folder):
        folders[:] = sorted(name for name in folders)
        for name in sorted(files):
            if not name.startswith("."):
                lines.append("  " + os.path.relpath(os.path.join(root, name), folder).replace("\\", "/"))
    return "\n".join(lines)


def main() -> int:
    with tempfile.TemporaryDirectory() as folder:
        for name in FILES:
            with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                handle.write(name)
        os.makedirs(os.path.join(folder, "Images"))
        with open(os.path.join(folder, "Images", "photo.png"), "w", encoding="utf-8") as handle:
            handle.write("an older file with the same name")

        print("Before:\n" + listing(folder))
        print("\n$ python -m organizer <folder>        (dry run)")
        organizer([folder])
        print("\n$ python -m organizer <folder> --apply")
        organizer([folder, "--apply"], now=datetime(2025, 3, 10, 12, 0, 0))
        print("\nAfter:\n" + listing(folder))
        log = next(name for name in os.listdir(folder) if name.startswith(".organizer-log-"))
        print("\n$ python -m organizer --undo <log>")
        organizer(["--undo", os.path.join(folder, log)])
        print("\nAfter undo:\n" + listing(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
