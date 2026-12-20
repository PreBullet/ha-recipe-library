"""The diagnostics contain numbers and flags, never the content of the library."""

import json

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)

from custom_components.recipe_library.const import (
    CONF_AI_TEXT,
    CONF_LANGUAGE,
    CONF_TODO_LIST,
    DOMAIN,
)
from custom_components.recipe_library.storage import async_get_store

from .test_integration import JPEG


async def setup_with(hass: HomeAssistant, options: dict) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, data={}, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_an_empty_library_is_reported_with_zeros(
    hass: HomeAssistant, hass_client, image_dir
) -> None:
    entry = await setup_with(hass, {})

    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)

    assert diagnostics["library"] == {
        "recipes": 0,
        "tags": 0,
        "recipes_with_photo": 0,
        "photo_files": 0,
    }
    assert diagnostics["settings"] == {
        "language": None,
        "shopping_list_chosen": False,
        "ai_entities_chosen": {
            "ai_text": False,
            "ai_image": False,
        },
        "gemini_key_saved": False,
        "gemini_model": "gemini-3.8-flash",
    }
    assert diagnostics["integration_version"]


async def test_counts_and_flags_but_no_content(
    hass: HomeAssistant, hass_client, image_dir
) -> None:
    entry = await setup_with(
        hass,
        {
            CONF_LANGUAGE: "de",
            CONF_TODO_LIST: "todo.private_list_name",
            CONF_AI_TEXT: "ai_task.private_model_name",
        },
    )
    store = async_get_store(hass)
    photo = await hass.async_add_executor_job(store.images.save, JPEG, "jpg")
    tag = store.library.create_tag("Secret category")
    store.library.save_recipe(
        {
            "title": "Grandma's secret recipe",
            "ingredients": ["a secret ingredient"],
            "tags": [tag["id"]],
            "image": photo,
        },
    )

    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, entry)

    assert diagnostics["library"] == {
        "recipes": 1,
        "tags": 1,
        "recipes_with_photo": 1,
        "photo_files": 1,
    }
    assert diagnostics["settings"]["language"] == "de"
    assert diagnostics["settings"]["shopping_list_chosen"] is True
    assert diagnostics["settings"]["ai_entities_chosen"]["ai_text"] is True
    text = json.dumps(diagnostics)
    for private in (
        "secret",
        "Secret",
        "private_list_name",
        "private_model_name",
        photo,
    ):
        assert private not in text
