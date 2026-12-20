"""Tests for the Gemini settings in the options of the integration.

The API key is entered in a password field, is never put into the form again
and is only changed on purpose: an empty field keeps it, a new key replaces
it and a switch removes it.
"""

import json

import pytest
from homeassistant.data_entry_flow import FlowResultType, InvalidData

from custom_components.recipe_library.ai_settings import (
    gemini_api_key,
    gemini_model,
    valid_api_key,
)
from custom_components.recipe_library.const import (
    CONF_AI_TEXT,
    CONF_GEMINI_API_KEY,
    CONF_GEMINI_MODEL,
    CONF_GEMINI_REMOVE_KEY,
    CONF_LANGUAGE,
    DEFAULT_GEMINI_MODEL,
    GEMINI_MODELS,
)

from .google_fake import OTHER_KEY, TEST_KEY
from .serialization import form_fields
from .test_ai_settings import setup_entry, suggested


async def open_form(hass, entry):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    return result


async def save(hass, entry, user_input: dict):
    """Open the form and send ``user_input``; return the result."""
    result = await open_form(hass, entry)
    return await hass.config_entries.options.async_configure(
        result["flow_id"], user_input
    )


# -- reading the settings


@pytest.mark.parametrize(
    "key",
    [TEST_KEY, OTHER_KEY, "A" * 10, "A" * 256, "AQ.Ab8RN6-_tokenLooksLikeThis.1234"],
)
def test_a_key_of_every_plausible_shape_is_accepted(key: str) -> None:
    assert valid_api_key(key)
    assert gemini_api_key({CONF_GEMINI_API_KEY: key}) == key


@pytest.mark.parametrize(
    "key",
    [None, "", "A" * 9, "A" * 257, "a b" * 5, "key\n" + "A" * 10, "A" * 10 + "\n",
     "ключ" * 5, 12345678901, b"A" * 20, ["A" * 20]],
)  # fmt: skip
def test_what_is_no_key_is_not_a_key(key) -> None:
    assert not valid_api_key(key)
    assert gemini_api_key({CONF_GEMINI_API_KEY: key}) is None


def test_the_model_falls_back_to_the_default() -> None:
    assert gemini_model({}) == DEFAULT_GEMINI_MODEL
    assert gemini_model({CONF_GEMINI_MODEL: "gemini-1.0-pro"}) == DEFAULT_GEMINI_MODEL
    assert gemini_model({CONF_GEMINI_MODEL: GEMINI_MODELS[-1]}) == GEMINI_MODELS[-1]


# -- the form


async def test_the_key_field_is_a_password_field(hass) -> None:
    entry = await setup_entry(hass)
    result = await open_form(hass, entry)

    fields = {f["name"]: f for f in form_fields(result["data_schema"])}

    assert fields[CONF_GEMINI_API_KEY]["selector"]["text"]["type"] == "password"
    assert fields[CONF_GEMINI_API_KEY]["optional"] is True
    model = fields[CONF_GEMINI_MODEL]["selector"]["select"]
    assert model["options"] == list(GEMINI_MODELS)
    assert model["custom_value"] is False
    assert "boolean" in fields[CONF_GEMINI_REMOVE_KEY]["selector"]


async def test_the_form_never_shows_the_saved_key(hass) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})

    result = await open_form(hass, entry)

    assert suggested(result["data_schema"])[CONF_GEMINI_API_KEY] is None
    assert TEST_KEY not in json.dumps(form_fields(result["data_schema"]))
    assert TEST_KEY not in str(result)
    assert TEST_KEY not in repr(result["data_schema"].schema)


async def test_the_form_shows_the_chosen_model_and_a_retired_one_as_default(
    hass,
) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_MODEL: GEMINI_MODELS[1]})
    result = await open_form(hass, entry)
    assert suggested(result["data_schema"])[CONF_GEMINI_MODEL] == GEMINI_MODELS[1]

    hass.config_entries.async_update_entry(
        entry, options={CONF_GEMINI_MODEL: "gemini-retired"}
    )
    result = await open_form(hass, entry)
    assert suggested(result["data_schema"])[CONF_GEMINI_MODEL] == DEFAULT_GEMINI_MODEL


# -- saving


async def test_a_key_can_be_saved(hass) -> None:
    entry = await setup_entry(hass)

    result = await save(hass, entry, {CONF_GEMINI_API_KEY: TEST_KEY})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}
    assert gemini_api_key(entry.options) == TEST_KEY


async def test_a_pasted_key_loses_the_spaces_around_it(hass) -> None:
    entry = await setup_entry(hass)

    await save(hass, entry, {CONF_GEMINI_API_KEY: f"  {TEST_KEY}\n"})

    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}


@pytest.mark.parametrize(
    "empty", [{}, {CONF_GEMINI_API_KEY: ""}, {CONF_GEMINI_API_KEY: "   "}]
)
async def test_an_empty_field_keeps_the_saved_key(hass, empty: dict) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})

    result = await save(hass, entry, empty)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}


async def test_a_new_key_replaces_the_old_one(hass) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})

    await save(hass, entry, {CONF_GEMINI_API_KEY: OTHER_KEY})

    assert entry.options == {CONF_GEMINI_API_KEY: OTHER_KEY}


async def test_the_switch_removes_the_saved_key(hass) -> None:
    entry = await setup_entry(
        hass, {CONF_GEMINI_API_KEY: TEST_KEY, CONF_GEMINI_MODEL: GEMINI_MODELS[1]}
    )

    result = await save(
        hass,
        entry,
        {CONF_GEMINI_REMOVE_KEY: True, CONF_GEMINI_MODEL: GEMINI_MODELS[1]},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_GEMINI_MODEL: GEMINI_MODELS[1]}
    assert gemini_api_key(entry.options) is None


async def test_the_switch_itself_is_never_saved(hass) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})

    await save(hass, entry, {CONF_GEMINI_REMOVE_KEY: False})

    assert CONF_GEMINI_REMOVE_KEY not in entry.options
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}


async def test_removing_when_there_is_no_key_is_harmless(hass) -> None:
    entry = await setup_entry(hass, {CONF_LANGUAGE: "de"})

    result = await save(
        hass, entry, {CONF_GEMINI_REMOVE_KEY: True, CONF_LANGUAGE: "de"}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_LANGUAGE: "de"}


@pytest.mark.parametrize(
    "other",
    [
        {CONF_LANGUAGE: "de"},
        {CONF_AI_TEXT: "ai_task.text_model"},
        {CONF_GEMINI_MODEL: GEMINI_MODELS[2]},
        {},
    ],
)
async def test_changing_other_settings_does_not_lose_the_key(hass, other: dict) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})

    result = await save(hass, entry, other)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY, **other}


async def test_changing_the_key_does_not_lose_the_other_settings(hass) -> None:
    entry = await setup_entry(
        hass,
        {
            CONF_GEMINI_API_KEY: TEST_KEY,
            CONF_GEMINI_MODEL: GEMINI_MODELS[1],
            CONF_LANGUAGE: "de",
        },
    )

    await save(
        hass,
        entry,
        {
            CONF_GEMINI_API_KEY: OTHER_KEY,
            CONF_GEMINI_MODEL: GEMINI_MODELS[1],
            CONF_LANGUAGE: "de",
        },
    )

    assert entry.options == {
        CONF_GEMINI_API_KEY: OTHER_KEY,
        CONF_GEMINI_MODEL: GEMINI_MODELS[1],
        CONF_LANGUAGE: "de",
    }


async def test_the_model_can_only_be_one_of_the_list(hass) -> None:
    entry = await setup_entry(hass)
    result = await open_form(hass, entry)

    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(
            result["flow_id"], {CONF_GEMINI_MODEL: "gemini-2.0-flash"}
        )

    assert entry.options == {}


@pytest.mark.parametrize("model", GEMINI_MODELS)
async def test_every_model_of_the_list_can_be_chosen(hass, model: str) -> None:
    entry = await setup_entry(hass)

    await save(hass, entry, {CONF_GEMINI_MODEL: model})

    assert entry.options == {CONF_GEMINI_MODEL: model}


@pytest.mark.parametrize(
    "key", ["short", "has a space in it 12345", "x" * 300, "umlaut-ü-0123456789"]
)
async def test_something_that_is_no_key_is_refused_and_nothing_changes(
    hass, key: str
) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})
    result = await open_form(hass, entry)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_GEMINI_API_KEY: key, CONF_LANGUAGE: "de"}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_GEMINI_API_KEY: "invalid_api_key"}
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}
    # What was typed stays in the form, except for the key.
    shown = suggested(result["data_schema"])
    assert shown[CONF_LANGUAGE] == "de"
    assert shown[CONF_GEMINI_API_KEY] is None
    assert key not in str(result)


async def test_a_new_key_together_with_the_removal_is_refused(hass) -> None:
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})
    result = await open_form(hass, entry)

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_GEMINI_API_KEY: OTHER_KEY, CONF_GEMINI_REMOVE_KEY: True},
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_GEMINI_REMOVE_KEY: "key_and_remove"}
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}
    assert OTHER_KEY not in str(result) and TEST_KEY not in str(result)


async def test_the_form_can_be_corrected_after_an_error(hass) -> None:
    entry = await setup_entry(hass)
    result = await open_form(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_GEMINI_API_KEY: "too short"}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_GEMINI_API_KEY: TEST_KEY}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_GEMINI_API_KEY: TEST_KEY}


# -- installations of older versions


async def test_an_old_setting_for_the_video_entity_does_no_harm(hass) -> None:
    entry = await setup_entry(
        hass, {"ai_video": "ai_task.google_ai_task", CONF_AI_TEXT: "ai_task.text"}
    )

    result = await open_form(hass, entry)

    assert "ai_video" not in suggested(result["data_schema"])
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_AI_TEXT: "ai_task.text"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    # Saving drops the old value, everything else stays.
    assert entry.options == {CONF_AI_TEXT: "ai_task.text"}


async def test_an_installation_without_a_key_loads_and_has_no_key(hass) -> None:
    entry = await setup_entry(hass, {CONF_LANGUAGE: "de"})

    assert entry.state.value == "loaded"
    assert gemini_api_key(entry.options) is None
