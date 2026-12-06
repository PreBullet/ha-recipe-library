"""Fail if a module of the integration is covered less than the minimum.

Run the tests with a JSON report first::

    pytest --cov=custom_components.recipe_library --cov-report=json

The Home Assistant quality scale asks for more than 95 % for every module, not
only for the sum, so a single module with a gap is reported on its own.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

MINIMUM = 95.0
REPORT = Path("coverage.json")


def main() -> int:
    """Print the modules below the minimum and return the exit code."""
    if not REPORT.is_file():
        print(f"{REPORT} not found: run pytest with --cov-report=json first")
        return 2
    files = json.loads(REPORT.read_text(encoding="utf-8"))["files"]
    below = {
        name: data["summary"]["percent_covered"]
        for name, data in files.items()
        if data["summary"]["percent_covered"] < MINIMUM
    }
    for name, percent in sorted(below.items()):
        print(f"{name}: {percent:.1f} % (minimum {MINIMUM:.0f} %)")
    if below:
        return 1
    print(f"All {len(files)} modules are covered at least {MINIMUM:.0f} %.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
