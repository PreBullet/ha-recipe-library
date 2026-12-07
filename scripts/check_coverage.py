"""Fail if a module of the integration is not covered by more than the minimum.

Run the tests with a JSON report first::

    pytest --cov=custom_components.recipe_library --cov-report=json

The Home Assistant quality scale asks for more than 95 % for every module, not
only for the sum, so a single module with a gap is reported on its own. Exactly
95 % is not enough.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

MINIMUM = 95.0
REPORT = Path("coverage.json")


def modules_not_above(
    files: Mapping[str, Any], minimum: float = MINIMUM
) -> dict[str, float]:
    """Return the modules (with their percentage) not covered above ``minimum``."""
    percentages = {
        name: data["summary"]["percent_covered"] for name, data in files.items()
    }
    return {
        name: percent for name, percent in percentages.items() if percent <= minimum
    }


def main() -> int:
    """Print the modules that are not above the minimum and return the exit code."""
    if not REPORT.is_file():
        print(f"{REPORT} not found: run pytest with --cov-report=json first")
        return 2
    files = json.loads(REPORT.read_text(encoding="utf-8"))["files"]
    failing = modules_not_above(files)
    for name, percent in sorted(failing.items()):
        print(f"{name}: {percent:.2f} % (must be more than {MINIMUM:g} %)")
    if failing:
        return 1
    print(f"All {len(files)} modules are covered more than {MINIMUM:g} %.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
