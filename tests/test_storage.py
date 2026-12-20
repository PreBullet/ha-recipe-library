"""Loading the library and cleaning up photos, with Home Assistant's own Store.

The test environment normally replaces how a ``Store`` reads its file, so a file
that is missing or corrupt never reaches the real code. The tests here put the
real method back and write real files, so what Home Assistant does with a
corrupt file (it renames it and returns ``None``) is the behaviour under test,
not an assumption about it.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import STORAGE_DIR, Store

from custom_components.recipe_library.const import (
    IMAGE_CLEANUP_MIN_AGE,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from custom_components.recipe_library.storage import RecipeStore

# Read at import time, before the test environment replaces it.
REAL_ASYNC_LOAD = Store._async_load
try:  # Home Assistant 2026.12 reads and writes through this class
    from homeassistant.helpers.storage import _FileStoreIO as REAL_FILE_IO
except ImportError:  # older versions
    REAL_FILE_IO = None

DAY = 24 * 3600


@pytest.fixture
def data_file(hass: HomeAssistant, image_dir: Path) -> Iterator[Path]:
    """Return the path of the data file; Home Assistant reads it for real.

    ``patch`` is used on purpose: it is undone before the ``hass`` fixture
    removes its own replacement, so the test environment stays intact.
    """
    path = Path(hass.config.path(STORAGE_DIR, STORAGE_KEY))
    image_dir.mkdir(parents=True, exist_ok=True)
    if REAL_FILE_IO is not None:
        replacement = patch("homeassistant.helpers.storage._FileStoreIO", REAL_FILE_IO)
    else:
        replacement = patch.object(Store, "_async_load", REAL_ASYNC_LOAD)
    with replacement:
        yield path


def write_data_file(path: Path, data: dict[str, Any]) -> None:
    """Write the data file the way Home Assistant stores it."""
    path.write_text(
        json.dumps(
            {
                "version": STORAGE_VERSION,
                "minor_version": 1,
                "key": STORAGE_KEY,
                "data": data,
            }
        ),
        encoding="utf-8",
    )


def add_photo(image_dir: Path, age: float) -> str:
    """Create a photo file that is ``age`` seconds old and return its name."""
    name = f"{uuid.uuid4().hex}.jpg"
    path = image_dir / name
    path.write_bytes(b"\xff\xd8\xff\xe0photo")
    modified = time.time() - age
    os.utime(path, (modified, modified))
    return name


async def load_and_clean_up(hass: HomeAssistant) -> RecipeStore:
    """Load the library like the setup does, then clean up the photos."""
    store = RecipeStore(hass)
    await store.async_load()
    await store.async_cleanup_images()
    return store


async def test_valid_empty_library_is_cleaned_up(
    hass: HomeAssistant, data_file: Path, image_dir: Path
) -> None:
    """A file that was read and lists no recipes is an empty library for sure."""
    write_data_file(data_file, {"version": 1, "tags": [], "recipes": []})
    old = add_photo(image_dir, 3 * DAY)
    recent = add_photo(image_dir, 60)
    foreign = image_dir / "notes.txt"
    foreign.write_text("not a photo")
    os.utime(foreign, (time.time() - 3 * DAY,) * 2)

    store = await load_and_clean_up(hass)

    assert store.library.snapshot()["recipes"] == []
    assert not (image_dir / old).exists()  # old and no recipe uses it
    assert (image_dir / recent).exists()  # may still be in an open form
    assert foreign.exists()  # not a photo of ours, never touched


async def test_missing_data_file_keeps_all_photos(
    hass: HomeAssistant, data_file: Path, image_dir: Path
) -> None:
    """Without a data file nothing shows that the library is really empty."""
    assert not data_file.exists()
    old = add_photo(image_dir, 3 * DAY)

    store = await load_and_clean_up(hass)

    assert store.library.snapshot()["recipes"] == []
    assert (image_dir / old).exists()


async def test_corrupt_data_file_keeps_all_photos(
    hass: HomeAssistant, data_file: Path, image_dir: Path
) -> None:
    """A corrupt file is renamed by Home Assistant, which then returns nothing.

    The recipes may be restored from the renamed file, so their photos stay.
    """
    data_file.parent.mkdir(parents=True, exist_ok=True)
    data_file.write_text('{"version": 1, "data": {"recipes": [', encoding="utf-8")
    old = add_photo(image_dir, 3 * DAY)

    store = await load_and_clean_up(hass)

    assert store.library.snapshot()["recipes"] == []
    assert not data_file.exists()  # Home Assistant moved it aside ...
    assert list(data_file.parent.glob(f"{STORAGE_KEY}.corrupt.*"))  # ... like this
    assert (image_dir / old).exists()


async def test_unreadable_recipes_keep_all_photos(
    hass: HomeAssistant, data_file: Path, image_dir: Path
) -> None:
    """Recipes in the file that could not be read are not an empty library."""
    write_data_file(
        data_file, {"version": 1, "tags": [], "recipes": ["no recipe", {"no": "id"}]}
    )
    old = add_photo(image_dir, 3 * DAY)

    store = await load_and_clean_up(hass)

    assert store.library.snapshot()["recipes"] == []
    assert (image_dir / old).exists()


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({"version": 1, "tags": []}, id="no-recipes-field"),
        pytest.param({"version": 1, "tags": [], "recipes": None}, id="null"),
        pytest.param({"version": 1, "tags": [], "recipes": "none"}, id="text"),
        pytest.param({"version": 1, "tags": [], "recipes": {}}, id="empty-object"),
        pytest.param({"version": 1, "tags": [], "recipes": 0}, id="zero"),
    ],
)
async def test_recipes_not_stated_as_an_empty_list_keep_all_photos(
    hass: HomeAssistant, data_file: Path, image_dir: Path, data: dict[str, Any]
) -> None:
    """A valid file only counts as empty if it says ``"recipes": []``.

    The library loads such a file as empty too, but the file does not say that
    there are no recipes, so nothing shows that the photos are unused.
    """
    write_data_file(data_file, data)
    old = add_photo(image_dir, 3 * DAY)

    store = await load_and_clean_up(hass)

    assert store.library.snapshot()["recipes"] == []
    assert (image_dir / old).exists()


UNREADABLE_ENTRIES = [
    pytest.param("text", id="text"),
    pytest.param(5, id="number"),
    pytest.param(None, id="null"),
    pytest.param(["r2"], id="list"),
    pytest.param({"title": "No id"}, id="no-id"),
    pytest.param({"id": 5, "title": "Number id"}, id="id-number"),
    pytest.param({"id": None, "title": "Null id"}, id="id-null"),
]


@pytest.mark.parametrize("entry", UNREADABLE_ENTRIES)
@pytest.mark.parametrize("first", [True, False], ids=["first", "last"])
async def test_unreadable_entry_next_to_a_valid_recipe_keeps_all_photos(
    hass: HomeAssistant,
    data_file: Path,
    image_dir: Path,
    caplog: pytest.LogCaptureFixture,
    entry: Any,
    first: bool,
) -> None:
    """The library is not empty, but a recipe was skipped: no photo is removed.

    The photo of the skipped recipe looks unused, and it is old. The valid
    recipe is loaded and usable all the same.
    """
    used = add_photo(image_dir, 3 * DAY)
    looks_unused = add_photo(image_dir, 3 * DAY)
    valid = {"id": "r1", "title": "Soup", "image": used}
    entries = [entry, valid] if first else [valid, entry]
    write_data_file(data_file, {"version": 1, "tags": [], "recipes": entries})

    store = await load_and_clean_up(hass)

    assert [r["title"] for r in store.library.snapshot()["recipes"]] == ["Soup"]
    assert (image_dir / used).exists()
    assert (image_dir / looks_unused).exists()
    assert "1 stored recipe(s) could not be read" in caplog.text


@pytest.mark.parametrize(
    "reference",
    [
        pytest.param("photo.jpg", id="wrong-name"),
        pytest.param(f"{'A' * 32}.jpg", id="upper-case-name"),
        pytest.param(5, id="number"),
        pytest.param(["x"], id="list"),
        pytest.param({"name": "x"}, id="object"),
        pytest.param(False, id="false"),
    ],
)
async def test_unusable_photo_reference_keeps_all_photos(
    hass: HomeAssistant,
    data_file: Path,
    image_dir: Path,
    caplog: pytest.LogCaptureFixture,
    reference: Any,
) -> None:
    """A valid recipe with a damaged photo reference: its photo looks unused.

    Both recipes are loaded, and no photo is removed, old or not.
    """
    used = add_photo(image_dir, 3 * DAY)
    looks_unused = add_photo(image_dir, 3 * DAY)
    write_data_file(
        data_file,
        {
            "version": 1,
            "tags": [],
            "recipes": [
                {"id": "r1", "title": "Soup", "image": reference},
                {"id": "r2", "title": "Stew", "image": used},
            ],
        },
    )

    store = await load_and_clean_up(hass)

    assert [r["title"] for r in store.library.snapshot()["recipes"]] == ["Soup", "Stew"]
    assert (image_dir / used).exists()
    assert (image_dir / looks_unused).exists()
    assert "1 stored recipe(s) could not be read completely" in caplog.text


@pytest.mark.parametrize(
    "extra",
    [{}, {"image": None}, {"image": ""}],
    ids=["missing", "null", "empty"],
)
async def test_recipes_without_a_photo_do_not_stop_the_cleanup(
    hass: HomeAssistant,
    data_file: Path,
    image_dir: Path,
    caplog: pytest.LogCaptureFixture,
    extra: dict[str, Any],
) -> None:
    """No photo reference (older recipes) is normal: the cleanup runs as usual."""
    old = add_photo(image_dir, 3 * DAY)
    write_data_file(
        data_file,
        {"version": 1, "tags": [], "recipes": [{"id": "r1", "title": "Soup", **extra}]},
    )

    await load_and_clean_up(hass)

    assert not (image_dir / old).exists()
    assert "could not be read" not in caplog.text


async def test_recipe_replaced_by_the_same_id_keeps_all_photos(
    hass: HomeAssistant, data_file: Path, image_dir: Path
) -> None:
    """Two entries with one id: the first is not loaded, its photo stays."""
    first = add_photo(image_dir, 3 * DAY)
    second = add_photo(image_dir, 3 * DAY)
    write_data_file(
        data_file,
        {
            "version": 1,
            "tags": [],
            "recipes": [
                {"id": "r1", "title": "First", "image": first},
                {"id": "r1", "title": "Second", "image": second},
            ],
        },
    )

    store = await load_and_clean_up(hass)

    assert [r["title"] for r in store.library.snapshot()["recipes"]] == ["Second"]
    assert (image_dir / first).exists()
    assert (image_dir / second).exists()


async def test_library_with_recipes_is_cleaned_up(
    hass: HomeAssistant,
    data_file: Path,
    image_dir: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Old, new and used photos: only the old one without a recipe goes."""
    used = add_photo(image_dir, 3 * DAY)
    old = add_photo(image_dir, 3 * DAY)
    just_below = add_photo(image_dir, IMAGE_CLEANUP_MIN_AGE - 600)
    write_data_file(
        data_file,
        {
            "version": 1,
            "tags": [],
            "recipes": [{"id": "r1", "title": "Soup", "image": used}],
        },
    )

    await load_and_clean_up(hass)

    assert (image_dir / used).exists()  # a recipe uses it
    assert not (image_dir / old).exists()
    assert (image_dir / just_below).exists()  # still inside the grace period
    assert "could not be read" not in caplog.text
