"""Tests for the AI settings: which AI Task entity runs which import job."""

import json
from pathlib import Path

import pytest
import voluptuous as vol
import voluptuous_serialize
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import config_validation as cv
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.recipe_library.ai_settings import entity_for_job
from custom_components.recipe_library.const import (
    AI_JOBS,
    CONF_AI_IMAGE,
    CONF_AI_TEXT,
    CONF_AI_VIDEO,
    CONF_LANGUAGE,
    CONF_TODO_LIST,
    DOMAIN,
)

INTEGRATION = Path(__file__).parent.parent / "custom_components" / DOMAIN
TRANSLATIONS = INTEGRATION / "translations"


async def setup_entry(hass: HomeAssistant, options: dict | None = None):
    """Set up the integration with a config entry."""
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=DOMAIN, data={}, options=options or {}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


def suggested(schema) -> dict:
    """Return the suggested value of every field of a form schema."""
    return {
        str(key): (key.description or {}).get("suggested_value")
        for key in schema.schema
    }


# -- reading the choice


def test_entity_for_job_returns_the_chosen_entity() -> None:
    options = {CONF_AI_IMAGE: "ai_task.openai_images"}
    assert entity_for_job(options, CONF_AI_IMAGE) == "ai_task.openai_images"


@pytest.mark.parametrize("options", [{}, {CONF_AI_VIDEO: ""}, {CONF_AI_VIDEO: None}])
def test_entity_for_job_is_none_without_a_choice(options: dict) -> None:
    # None means: pass no entity and let Home Assistant use its default.
    assert entity_for_job(options, CONF_AI_VIDEO) is None


def test_entity_for_job_rejects_unknown_jobs() -> None:
    with pytest.raises(ValueError):
        entity_for_job({}, "ai_music")


# -- the options form


async def test_options_form_has_one_optional_field_per_setting(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    fields = {str(key): key for key in result["data_schema"].schema}
    assert set(fields) == {CONF_LANGUAGE, CONF_TODO_LIST, *AI_JOBS}
    # Optional: leaving a field empty means Home Assistant's default.
    assert all(isinstance(key, vol.Optional) for key in fields.values())


async def test_options_form_is_serializable_and_lists_only_the_right_entities(
    hass: HomeAssistant,
) -> None:
    """The frontend gets this structure, so it must serialize and filter."""
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    fields = voluptuous_serialize.convert(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )

    assert {f["name"] for f in fields} == {CONF_LANGUAGE, CONF_TODO_LIST, *AI_JOBS}
    by_name = {f["name"]: f for f in fields}
    for job in AI_JOBS:
        assert by_name[job]["selector"]["entity"]["domain"] == ["ai_task"]
    assert by_name[CONF_TODO_LIST]["selector"]["entity"]["domain"] == ["todo"]


async def test_the_form_offers_only_to_do_lists_that_can_take_items(
    hass: HomeAssistant,
) -> None:
    """A list that cannot create items would only fail when it is used."""
    from homeassistant.components.todo import TodoListEntityFeature  # noqa: PLC0415

    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    fields = voluptuous_serialize.convert(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )

    todo = next(f for f in fields if f["name"] == CONF_TODO_LIST)
    assert todo["selector"]["entity"]["filter"] == [
        {"supported_features": [int(TodoListEntityFeature.CREATE_TODO_ITEM)]}
    ]


def test_the_ai_task_pickers_have_no_feature_filter() -> None:
    """Such a filter makes Home Assistant import the ai_task component.

    That needs packages of the conversation integration, which are not
    installed on every Home Assistant, and would break the settings dialog.
    The to-do picker may filter: the to-do component is always there.
    """
    source = (INTEGRATION / "config_flow.py").read_text()
    assert "components.ai_task" not in source
    ai_picker = source.split("def _ai_task_selector")[1].split("def _todo_list")[0]
    assert "supported_features" not in ai_picker
    assert "filter=" not in ai_picker


async def test_saving_stores_the_choice_per_job(hass: HomeAssistant) -> None:
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_AI_TEXT: "ai_task.text_model",
            CONF_AI_IMAGE: "ai_task.vision_model",
            CONF_AI_VIDEO: "ai_task.video_model",
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_AI_TEXT: "ai_task.text_model",
        CONF_AI_IMAGE: "ai_task.vision_model",
        CONF_AI_VIDEO: "ai_task.video_model",
    }
    assert entity_for_job(entry.options, CONF_AI_VIDEO) == "ai_task.video_model"


async def test_reopening_shows_the_saved_choice_and_allows_changes(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(
        hass, {CONF_AI_IMAGE: "ai_task.vision_a", CONF_AI_VIDEO: "ai_task.video_a"}
    )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert suggested(result["data_schema"]) == {
        CONF_LANGUAGE: None,
        CONF_TODO_LIST: None,
        CONF_AI_TEXT: None,
        CONF_AI_IMAGE: "ai_task.vision_a",
        CONF_AI_VIDEO: "ai_task.video_a",
    }

    # Change one job and leave another untouched.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_AI_IMAGE: "ai_task.vision_b", CONF_AI_VIDEO: "ai_task.video_a"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_AI_IMAGE: "ai_task.vision_b",
        CONF_AI_VIDEO: "ai_task.video_a",
    }


async def test_clearing_every_field_goes_back_to_the_default(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass, {CONF_AI_IMAGE: "ai_task.vision_a"})
    result = await hass.config_entries.options.async_init(entry.entry_id)

    # The frontend omits cleared fields.
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {}
    assert entity_for_job(entry.options, CONF_AI_IMAGE) is None


async def test_the_preferred_language_is_stored_with_the_ai_choices(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LANGUAGE: "de", CONF_AI_TEXT: "ai_task.text_model"}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_LANGUAGE: "de", CONF_AI_TEXT: "ai_task.text_model"}


async def test_the_form_is_a_language_picker_with_native_names(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    fields = voluptuous_serialize.convert(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )

    language = next(f for f in fields if f["name"] == CONF_LANGUAGE)
    assert language["selector"]["language"]["native_name"] is True


async def test_reopening_shows_the_saved_language_and_it_can_be_cleared(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass, {CONF_LANGUAGE: "de"})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert suggested(result["data_schema"])[CONF_LANGUAGE] == "de"

    # The frontend omits a cleared field: back to the language of Home Assistant.
    result = await hass.config_entries.options.async_configure(result["flow_id"], {})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {}


async def test_changing_the_language_does_not_reload_the_library(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass)
    store = hass.data[DOMAIN]
    result = await hass.config_entries.options.async_init(entry.entry_id)

    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LANGUAGE: "fr"}
    )
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert hass.data[DOMAIN] is store


@pytest.mark.parametrize("entity_id", ["light.kitchen", "conversation.assistant"])
async def test_only_ai_task_entities_are_accepted(
    hass: HomeAssistant, entity_id: str
) -> None:
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"], {CONF_AI_TEXT: entity_id}
        )

    assert entry.options == {}


async def test_changing_the_choice_does_not_reload_the_library(
    hass: HomeAssistant,
) -> None:
    """The choice is read when an import runs, so the library keeps running."""
    entry = await setup_entry(hass)
    store = hass.data[DOMAIN]
    result = await hass.config_entries.options.async_init(entry.entry_id)

    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_AI_TEXT: "ai_task.text_model"}
    )
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert hass.data[DOMAIN] is store


# -- translations


@pytest.mark.parametrize("language", ["en", "de"])
def test_every_field_has_a_label_and_a_description(language: str) -> None:
    texts = json.loads((TRANSLATIONS / f"{language}.json").read_text())
    form = texts["options"]["step"]["init"]

    assert form["title"] and form["description"]
    assert set(form["data"]) == {CONF_LANGUAGE, CONF_TODO_LIST, *AI_JOBS}
    assert set(form["data_description"]) == {CONF_LANGUAGE, CONF_TODO_LIST, *AI_JOBS}
    assert all(form["data"].values()) and all(form["data_description"].values())
