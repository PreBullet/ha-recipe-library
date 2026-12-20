"""Tests for the AI settings: which AI Task entity runs which import job."""

import json
from pathlib import Path

import pytest
import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.recipe_library.ai_settings import entity_for_job
from custom_components.recipe_library.const import (
    AI_JOBS,
    CONF_AI_IMAGE,
    CONF_AI_TEXT,
    CONF_GEMINI_API_KEY,
    CONF_GEMINI_MODEL,
    CONF_GEMINI_REMOVE_KEY,
    CONF_LANGUAGE,
    CONF_TODO_LIST,
    DOMAIN,
)
from custom_components.recipe_library.storage import async_get_store

from .serialization import form_fields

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


@pytest.mark.parametrize("options", [{}, {CONF_AI_IMAGE: ""}, {CONF_AI_IMAGE: None}])
def test_entity_for_job_is_none_without_a_choice(options: dict) -> None:
    # None means: pass no entity and let Home Assistant use its default.
    assert entity_for_job(options, CONF_AI_IMAGE) is None


def test_the_video_is_no_job_of_an_ai_task_entity_any_more() -> None:
    # Videos are watched by Gemini with an API key of their own (see ai_video).
    assert AI_JOBS == (CONF_AI_TEXT, CONF_AI_IMAGE)
    with pytest.raises(ValueError):
        entity_for_job({"ai_video": "ai_task.old_choice"}, "ai_video")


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
    assert set(fields) == {CONF_LANGUAGE, CONF_TODO_LIST, *AI_JOBS, *GEMINI_FIELDS}
    # Optional: leaving a field empty means Home Assistant's default.
    assert all(isinstance(key, vol.Optional) for key in fields.values())


def frontend_offers(selector: dict, entity_id: str, features: int) -> bool:
    """Whether the Home Assistant frontend offers an entity in an entity picker.

    Mirrors ``ha-selector-entity`` as shipped in 2026.x: a ``domain`` next to the
    selector is moved into a filter only if there is no filter yet, so with a
    filter only the filter counts. An entry of the filter matches if the entity
    is of one of its domains and supports one of its features.
    """
    filters = selector.get("filter")
    if filters is None:
        filters = [{"domain": selector["domain"]}] if "domain" in selector else []
    if isinstance(filters, dict):
        filters = [filters]
    if not filters:
        return True
    domain = entity_id.split(".")[0]
    return any(
        (not f.get("domain") or domain in f["domain"])
        and (
            not f.get("supported_features")
            or any(features & bit for bit in f["supported_features"])
        )
        for f in filters
    )


GEMINI_FIELDS = (CONF_GEMINI_API_KEY, CONF_GEMINI_MODEL, CONF_GEMINI_REMOVE_KEY)

# An installation with a few of everything: (entity id, supported_features).
ENTITIES = [
    ("light.kitchen", 1),  # bit 1 means something else for a light
    ("sensor.temperature", 0),
    ("todo.shopping", 15),  # can create items
    ("todo.garden", 127),  # can create items
    ("todo.read_only", 8),  # cannot create items
    ("ai_task.provider_a", 3),
    ("ai_task.provider_b", 1),
]


async def test_options_form_is_serializable(hass: HomeAssistant) -> None:
    """The frontend gets this structure, so it must serialize."""
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    fields = form_fields(result["data_schema"])

    assert {f["name"] for f in fields} == {
        CONF_LANGUAGE,
        CONF_TODO_LIST,
        *AI_JOBS,
        *GEMINI_FIELDS,
    }


async def test_the_form_offers_only_the_right_entities(hass: HomeAssistant) -> None:
    """What the user can pick, as the frontend works it out from the form."""
    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    fields = form_fields(result["data_schema"])
    by_name = {
        f["name"]: f["selector"]["entity"]
        for f in fields
        if "entity" in f.get("selector", {})
    }

    def offered(field: str) -> list[str]:
        return [
            entity_id
            for entity_id, features in ENTITIES
            if frontend_offers(by_name[field], entity_id, features)
        ]

    # Only to-do lists, and only those that can take an item.
    assert offered(CONF_TODO_LIST) == ["todo.shopping", "todo.garden"]
    for job in AI_JOBS:
        assert offered(job) == ["ai_task.provider_a", "ai_task.provider_b"]


def test_the_frontend_model_notices_a_domain_next_to_a_filter() -> None:
    """The mistake that offered every entity: ``domain`` beside ``filter``."""
    broken = {"domain": ["todo"], "filter": [{"supported_features": [1]}]}
    assert frontend_offers(broken, "light.kitchen", 1)  # wrongly offered
    fixed = {"filter": [{"domain": ["todo"], "supported_features": [1]}]}
    assert not frontend_offers(fixed, "light.kitchen", 1)
    assert frontend_offers(fixed, "todo.shopping", 1)


async def test_the_to_do_filter_names_the_feature_flag(hass: HomeAssistant) -> None:
    """Items can only be added to a list that supports creating them."""
    from homeassistant.components.todo import TodoListEntityFeature  # noqa: PLC0415

    entry = await setup_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    fields = form_fields(result["data_schema"])

    todo = next(f for f in fields if f["name"] == CONF_TODO_LIST)
    assert todo["selector"]["entity"]["filter"] == [
        {
            "domain": ["todo"],
            "supported_features": [int(TodoListEntityFeature.CREATE_TODO_ITEM)],
        }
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
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_AI_TEXT: "ai_task.text_model",
        CONF_AI_IMAGE: "ai_task.vision_model",
    }
    assert entity_for_job(entry.options, CONF_AI_IMAGE) == "ai_task.vision_model"


async def test_reopening_shows_the_saved_choice_and_allows_changes(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(
        hass, {CONF_AI_IMAGE: "ai_task.vision_a", CONF_AI_TEXT: "ai_task.text_a"}
    )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert suggested(result["data_schema"]) == {
        CONF_LANGUAGE: None,
        CONF_TODO_LIST: None,
        CONF_AI_TEXT: "ai_task.text_a",
        CONF_AI_IMAGE: "ai_task.vision_a",
        CONF_GEMINI_API_KEY: None,
        CONF_GEMINI_MODEL: None,
        CONF_GEMINI_REMOVE_KEY: None,
    }

    # Change one job and leave another untouched.
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_AI_IMAGE: "ai_task.vision_b", CONF_AI_TEXT: "ai_task.text_a"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_AI_IMAGE: "ai_task.vision_b",
        CONF_AI_TEXT: "ai_task.text_a",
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

    fields = form_fields(result["data_schema"])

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
    store = async_get_store(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LANGUAGE: "fr"}
    )
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert async_get_store(hass) is store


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
    store = async_get_store(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_AI_TEXT: "ai_task.text_model"}
    )
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert async_get_store(hass) is store


# -- translations


@pytest.mark.parametrize("language", ["en", "de"])
def test_every_field_has_a_label_and_a_description(language: str) -> None:
    texts = json.loads((TRANSLATIONS / f"{language}.json").read_text())
    form = texts["options"]["step"]["init"]

    assert form["title"] and form["description"]
    fields = {CONF_LANGUAGE, CONF_TODO_LIST, *AI_JOBS, *GEMINI_FIELDS}
    assert set(form["data"]) == fields
    assert set(form["data_description"]) == fields
    assert all(form["data"].values()) and all(form["data_description"].values())
    # Every error the form can show has a text.
    assert set(texts["options"]["error"]) == {"invalid_api_key", "key_and_remove"}
    assert all(texts["options"]["error"].values())
