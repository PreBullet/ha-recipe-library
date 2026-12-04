"""The icon that Home Assistant shows for the integration (the brand folder)."""

import struct
from pathlib import Path

import pytest

BRAND = Path(__file__).parent.parent / "custom_components" / "recipe_library" / "brand"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
RGBA = 6  # PNG colour type with an alpha channel: the corners are transparent


def png_header(path: Path) -> tuple[int, int, int]:
    """Return width, height and colour type of a PNG file."""
    data = path.read_bytes()
    assert data[:8] == PNG_SIGNATURE, f"{path.name} is not a PNG file"
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[25]


@pytest.mark.parametrize(("name", "size"), [("icon.png", 256), ("icon@2x.png", 512)])
def test_the_icon_is_a_square_png_with_transparency(name: str, size: int) -> None:
    """Home Assistant asks for 256 px, and for 512 px on high resolution screens."""
    assert png_header(BRAND / name) == (size, size, RGBA)


def test_only_files_home_assistant_knows_are_in_the_folder() -> None:
    known = {
        f"{prefix}{kind}{suffix}.png"
        for prefix in ("", "dark_")
        for kind in ("icon", "logo")
        for suffix in ("", "@2x")
    }
    assert {path.name for path in BRAND.iterdir()} <= known
