"""Offline demo: runs the whole pipeline on a bundled sample feed.

No internet, nothing is sent and nothing is stored: it prints the digest that would be posted.

    python examples/demo.py
"""

import json
import os
import sys
import tempfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from digest.cli import build_parser, run  # noqa: E402


def main() -> int:
    with open(os.path.join(HERE, "sample_feed.xml"), "rb") as handle:
        sample = handle.read()
    with tempfile.TemporaryDirectory() as folder:
        config = os.path.join(folder, "feeds.json")
        with open(config, "w", encoding="utf-8") as handle:
            json.dump({"feeds": [{"name": "Sample News", "url": "bundled-sample"}]}, handle)
        args = build_parser().parse_args(
            ["--config", config, "--state", os.path.join(folder, "state.json"), "--title", "Morning digest"]
        )
        # a fixed "now" keeps the demo output the same every time (the sample feed is from March 2025)
        now = datetime(2025, 3, 10, 12, 0, tzinfo=timezone.utc)
        return run(args, fetch=lambda url: sample, now=now)


if __name__ == "__main__":
    sys.exit(main())
