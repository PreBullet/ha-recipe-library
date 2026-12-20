"""The manifest follows the rules that hassfest and the Marketplace check."""

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
MANIFEST = ROOT / "custom_components" / "recipe_library" / "manifest.json"


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_keys_are_sorted_like_hassfest_wants():
    keys = list(_manifest())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])


def test_one_to_three_categories():
    categories = _manifest()["categories"]
    assert 1 <= len(categories) <= 3
    assert len(set(categories)) == len(categories)
    for category in categories:
        assert category == category.lower()
        assert category.count(".") <= 1


def test_no_other_integration_is_needed():
    """The integration stands alone: its own Gemini key, no other integration."""
    manifest = _manifest()
    assert "after_dependencies" not in manifest
    assert manifest["dependencies"] == ["frontend", "http", "websocket_api"]
    assert manifest["requirements"] == []
