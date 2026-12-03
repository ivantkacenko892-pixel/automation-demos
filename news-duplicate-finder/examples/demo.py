"""Offline demo: finds duplicate headlines in the bundled sample (English and Ukrainian).

    python examples/demo.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from dupefinder.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main([os.path.join(HERE, "headlines.txt")]))
