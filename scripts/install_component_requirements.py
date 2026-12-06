"""Install the Python packages that some Home Assistant components need.

The tests load a few components of Home Assistant (for example AI Task and the
conversation component). Home Assistant installs the packages of a component
when it starts, but the tests do not, so they have to be installed first. This
reads them from the manifests of the installed Home Assistant, so they always
match its version::

    python scripts/install_component_requirements.py ai_task conversation todo

``--dry-run`` only prints the requirements.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import homeassistant


def requirements(components: list[str]) -> list[str]:
    """Return the requirements of the components and of what they depend on."""
    root = Path(homeassistant.__file__).parent / "components"
    seen: set[str] = set()
    found: set[str] = set()
    todo = list(components)
    while todo:
        name = todo.pop()
        manifest = root / name / "manifest.json"
        if name in seen or not manifest.is_file():
            continue
        seen.add(name)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        found.update(data.get("requirements", []))
        todo.extend(data.get("dependencies", []))
    return sorted(found)


def main(argv: list[str]) -> int:
    """Print or install the requirements and return the exit code."""
    dry_run = "--dry-run" in argv
    components = [arg for arg in argv if not arg.startswith("--")]
    needed = requirements(components)
    print("\n".join(needed))
    if dry_run or not needed:
        return 0
    return subprocess.call([sys.executable, "-m", "pip", "install", *needed])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
