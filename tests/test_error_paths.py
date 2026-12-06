"""Error answers of the WebSocket API and a setup that has to wait."""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.recipe_library.const import DOMAIN
from custom_components.recipe_library.images import ImageStore
from custom_components.recipe_library.storage import RecipeStore, async_get_store

from .test_integration import JPEG, call, encoded, setup_integration

NOT_FOUND = "does-not-exist"


async def test_setup_waits_when_the_saved_recipes_cannot_be_read(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An empty library must not replace recipes that could not be read."""

    async def broken(self: RecipeStore) -> None:
        raise HomeAssistantError("the file cannot be read")

    monkeypatch.setattr(RecipeStore, "async_load", broken)
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, data={})
    entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert async_get_store(hass) is None


@pytest.mark.parametrize(
    ("command", "data"),
    [
        ("tag/rename", {"tag_id": NOT_FOUND, "name": "New"}),
        ("tag/delete", {"tag_id": NOT_FOUND}),
        ("recipe/delete", {"recipe_id": NOT_FOUND}),
    ],
)
async def test_unknown_ids_are_answered_with_an_error(
    hass: HomeAssistant, hass_ws_client, command: str, data: dict
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, command, **data)

    assert not response["success"]
    assert response["error"]["code"] == "not_found"


async def test_a_photo_that_is_not_one_is_refused(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "image/upload", data="this is not a picture")

    assert response["error"]["code"] == "invalid_format"


async def test_a_photo_that_cannot_be_written_is_reported(
    hass: HomeAssistant,
    hass_ws_client,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def full_disk(self: ImageStore, data: bytes, extension: str) -> str:
        raise OSError("no space left on device")

    monkeypatch.setattr(ImageStore, "save", full_disk)
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "image/upload", data=encoded(JPEG))

    assert response["error"]["code"] == "write_failed"
    assert "Could not store the uploaded photo" in caplog.text


async def test_discarding_something_that_is_not_a_photo_name_is_refused(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "image/discard", image="../configuration.yaml")

    assert response["error"]["code"] == "invalid_format"


async def test_importing_nothing_is_refused(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="   ")

    assert response["error"]["code"] == "invalid_format"


async def test_translating_a_recipe_without_title_is_refused(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", title="  ")

    assert response["error"]["code"] == "invalid_format"
