"""Run the unit tests and the demo scripts of every project and print a summary."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECTS = sorted(path for path in ROOT.iterdir() if path.is_dir() and (path / "tests").is_dir())


def main() -> int:
    failed = []
    total = 0
    for project in PROJECTS:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover"],
            cwd=project,
            capture_output=True,
            text=True,
        )
        output = result.stderr + result.stdout
        match = re.search(r"Ran (\d+) tests?", output)
        count = int(match.group(1)) if match else 0
        total += count
        status = "OK" if result.returncode == 0 else "FAILED"

        # the demo scripts shown in the READMEs must keep working
        demo = project / "examples" / "demo.py"
        demo_note = ""
        if demo.exists():
            demo_result = subprocess.run(
                [sys.executable, str(demo)], cwd=project, capture_output=True, text=True, encoding="utf-8"
            )
            demo_note = "  demo OK" if demo_result.returncode == 0 else "  demo FAILED"
            if demo_result.returncode != 0:
                status = "FAILED"
                output += "\n" + demo_result.stderr

        print(f"{status:7} {project.name:28} {count:3} tests{demo_note}")
        if status == "FAILED":
            failed.append(project.name)
            print(output)
    print(f"\n{total} tests in {len(PROJECTS)} projects, {len(failed)} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
