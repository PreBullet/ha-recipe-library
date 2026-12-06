"""Tests for the shopping list: ingredients go to the chosen to-do list."""

import asyncio
import logging

import pytest
from homeassistant.const import EVENT_CALL_SERVICE
from homeassistant.core import Event, HomeAssistant, callback

from custom_components.recipe_library import shopping
from custom_components.recipe_library.const import CONF_TODO_LIST, DOMAIN
from custom_components.recipe_library.library import (
    MAX_LINE,
    MAX_LINES,
    InvalidDataError,
    LimitError,
)
from custom_components.recipe_library.storage import async_get_store

from .test_ai_settings import setup_entry
from .test_integration import call, setup_integration, subscribe
from .todo_fakes import FakeTodoList, setup_todo

SHOPPING = "todo.shopping"
ITEMS = ["200 g Spaghetti", "2 Eier", "1 Prise Salz"]


def error_code(response: dict) -> str:
    assert not response["success"]
    return response["error"]["code"]


async def setup_list(hass: HomeAssistant, **options) -> FakeTodoList:
    """Set up a to-do list called "Shopping" and the integration using it."""
    (shopping_list,) = await setup_todo(hass, FakeTodoList("Shopping", **options))
    await setup_entry(hass, {CONF_TODO_LIST: SHOPPING})
    return shopping_list


# -- reading the choice


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({CONF_TODO_LIST: "todo.shopping_list"}, "todo.shopping_list"),
        ({}, None),
        ({CONF_TODO_LIST: ""}, None),
        ({CONF_TODO_LIST: "light.kitchen"}, None),
        ({CONF_TODO_LIST: "shopping"}, None),
        ({CONF_TODO_LIST: None}, None),
        ({CONF_TODO_LIST: 5}, None),
    ],
)
def test_todo_list_is_the_chosen_entity_or_none(options: dict, expected) -> None:
    assert shopping.todo_list(options) == expected


# -- cleaning the items


def test_items_are_trimmed_and_kept_in_order() -> None:
    items = ["  200 g Mehl ", "1 Ei", "200 g Mehl"]
    # Two equal lines stay two items: nobody asked to merge them.
    assert shopping.clean_items(items) == ["200 g Mehl", "1 Ei", "200 g Mehl"]


def test_an_item_is_one_line() -> None:
    assert shopping.clean_items(["2 EL\n  Olivenöl\t(kalt gepresst)"]) == [
        "2 EL Olivenöl (kalt gepresst)"
    ]


def test_empty_items_are_dropped() -> None:
    assert shopping.clean_items(["", "  ", "Salz", "\n"]) == ["Salz"]


@pytest.mark.parametrize(
    "items", [[], ["", "   "], "Salz", None, {"a": "b"}, ["Salz", 3]]
)
def test_nothing_to_add_or_wrong_type_is_invalid(items) -> None:
    with pytest.raises(InvalidDataError):
        shopping.clean_items(items)


def test_an_item_that_is_too_long_is_invalid() -> None:
    assert shopping.clean_items(["x" * MAX_LINE]) == ["x" * MAX_LINE]
    with pytest.raises(InvalidDataError):
        shopping.clean_items(["x" * (MAX_LINE + 1)])


def test_there_is_a_limit_of_items() -> None:
    assert len(shopping.clean_items([f"Zutat {n}" for n in range(MAX_LINES)])) == (
        MAX_LINES
    )
    with pytest.raises(LimitError):
        shopping.clean_items([f"Zutat {n}" for n in range(MAX_LINES + 1)])


# -- the settings the card gets


async def test_the_card_gets_no_list_until_one_is_chosen(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    assert (await subscribe(client))["settings"] == {"todo_list": None}


async def test_the_card_gets_the_chosen_list(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_entry(hass, {CONF_TODO_LIST: SHOPPING})
    client = await hass_ws_client(hass)

    assert (await subscribe(client))["settings"] == {"todo_list": SHOPPING}


async def test_open_cards_learn_when_the_choice_changes(
    hass: HomeAssistant, hass_ws_client
) -> None:
    entry = await setup_entry(hass)
    store = async_get_store(hass)
    client = await hass_ws_client(hass)
    await subscribe(client)

    for options, expected in (
        ({CONF_TODO_LIST: SHOPPING}, SHOPPING),
        ({CONF_TODO_LIST: "todo.groceries"}, "todo.groceries"),
        ({}, None),
    ):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(result["flow_id"], options)
        # A card that is not told would wait for ever, so do not wait for ever.
        async with asyncio.timeout(2):
            event = await client.receive_json()
        assert event["type"] == "event"
        assert event["event"]["settings"] == {"todo_list": expected}
        # The recipes come along unchanged, nothing is reloaded.
        assert event["event"]["recipes"] == []
        assert async_get_store(hass) is store


async def test_a_card_that_unsubscribed_hears_nothing_about_the_choice(
    hass: HomeAssistant, hass_ws_client
) -> None:
    entry = await setup_entry(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    subscription = (await client.receive_json())["id"]
    await client.receive_json()
    await client.send_json_auto_id(
        {"type": "unsubscribe_events", "subscription": subscription}
    )
    assert (await client.receive_json())["success"]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_TODO_LIST: SHOPPING}
    )
    await hass.async_block_till_done()
    await client.send_json_auto_id({"type": "ping"})

    assert (await client.receive_json())["type"] == "pong"


# -- sending the items


async def test_every_ingredient_becomes_an_item_of_its_own(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert response["success"], response
    assert response["result"] == {"added": 3, "failed": []}
    assert shopping_list.summaries == ITEMS


async def test_the_items_are_cleaned_before_they_are_added(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=["  2 Eier ", "", "1 EL\nÖl"])

    assert response["result"] == {"added": 2, "failed": []}
    assert shopping_list.summaries == ["2 Eier", "1 EL Öl"]


async def test_items_go_only_to_the_chosen_list(
    hass: HomeAssistant, hass_ws_client
) -> None:
    chosen, other = await setup_todo(
        hass, FakeTodoList("Shopping"), FakeTodoList("Chores")
    )
    await setup_entry(hass, {CONF_TODO_LIST: SHOPPING})
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert response["success"]
    assert chosen.summaries == ITEMS
    assert other.summaries == []


async def test_the_card_cannot_name_another_list(
    hass: HomeAssistant, hass_ws_client
) -> None:
    """The command writes to the chosen list only, whatever a client sends."""
    chosen, other = await setup_todo(
        hass, FakeTodoList("Shopping"), FakeTodoList("Chores")
    )
    await setup_entry(hass, {CONF_TODO_LIST: SHOPPING})
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS, entity_id="todo.chores")

    assert error_code(response) == "invalid_format"
    assert chosen.summaries == other.summaries == []


async def test_without_a_chosen_list_nothing_is_added(
    hass: HomeAssistant, hass_ws_client
) -> None:
    (only,) = await setup_todo(hass, FakeTodoList("Shopping"))
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert error_code(response) == "todo_not_configured"
    assert only.summaries == []


async def test_a_chosen_list_that_does_not_exist_is_reported(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_entry(hass, {CONF_TODO_LIST: "todo.gone"})
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert error_code(response) == "todo_unavailable"


async def test_a_list_that_is_unavailable_is_reported(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass)
    shopping_list._attr_available = False
    shopping_list.async_write_ha_state()
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert error_code(response) == "todo_unavailable"
    assert shopping_list.summaries == []


async def test_the_to_do_integration_not_being_there_is_reported(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_entry(hass, {CONF_TODO_LIST: SHOPPING})
    client = await hass_ws_client(hass)
    hass.states.async_set(SHOPPING, "0")  # the entity exists, its integration not

    response = await call(client, "todo/add", items=ITEMS)

    assert error_code(response) == "todo_failed"


async def test_items_the_list_refuses_are_reported_and_the_others_added(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass, refuse={"2 Eier"})
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert response["success"]
    assert response["result"] == {"added": 2, "failed": ["2 Eier"]}
    assert shopping_list.summaries == ["200 g Spaghetti", "1 Prise Salz"]


async def test_a_list_that_takes_nothing_is_an_error(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass, refuse=set(ITEMS))
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert error_code(response) == "todo_failed"
    assert shopping_list.summaries == []


async def test_a_list_that_cannot_create_items_is_an_error(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass, can_create=False)
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert error_code(response) == "todo_failed"
    assert shopping_list.summaries == []


async def test_an_item_that_takes_too_long_does_not_hold_up_the_others(
    hass: HomeAssistant, hass_ws_client, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(shopping, "ADD_TIMEOUT", 0.05)
    shopping_list = await setup_list(hass, hang={"2 Eier"})
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=ITEMS)

    assert response["result"] == {"added": 2, "failed": ["2 Eier"]}
    assert shopping_list.summaries == ["200 g Spaghetti", "1 Prise Salz"]


@pytest.mark.parametrize(
    ("items", "code"),
    [
        ([], "invalid_format"),
        (["", "  "], "invalid_format"),
        (["x" * (MAX_LINE + 1)], "invalid_format"),
        ([f"Zutat {n}" for n in range(MAX_LINES + 1)], "limit_reached"),
    ],
)
async def test_unusable_items_are_rejected_and_nothing_is_added(
    hass: HomeAssistant, hass_ws_client, items: list[str], code: str
) -> None:
    shopping_list = await setup_list(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "todo/add", items=items)

    assert error_code(response) == code
    assert shopping_list.summaries == []


async def test_items_must_be_a_list_of_text(
    hass: HomeAssistant, hass_ws_client
) -> None:
    shopping_list = await setup_list(hass)
    client = await hass_ws_client(hass)

    for items in ("Salz", None, {"a": "b"}):
        response = await call(client, "todo/add", items=items)
        assert error_code(response) == "invalid_format", items
    assert shopping_list.summaries == []


async def test_every_user_can_use_the_shopping_list(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token: str
) -> None:
    """Like the recipes, the list is open to all users, not only to admins."""
    shopping_list = await setup_list(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)

    response = await call(client, "todo/add", items=ITEMS)

    assert response["success"], response
    assert shopping_list.summaries == ITEMS


async def test_the_service_call_points_back_to_the_request(
    hass: HomeAssistant, hass_ws_client
) -> None:
    await setup_list(hass)
    client = await hass_ws_client(hass)
    calls: list[Event] = []

    @callback
    def record(event: Event) -> None:
        if event.data["domain"] == "todo":
            calls.append(event)

    hass.bus.async_listen(EVENT_CALL_SERVICE, record)

    await call(client, "todo/add", items=["Salz"])
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert calls[0].data["service"] == "add_item"
    assert calls[0].context.parent_id


async def test_the_log_does_not_tell_what_is_on_the_list(
    hass: HomeAssistant, hass_ws_client, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    await setup_list(hass, refuse={"Geheime Zutat"})
    client = await hass_ws_client(hass)

    await call(client, "todo/add", items=["Geheime Zutat", "Salz"])

    # Home Assistant's own debug log of the request is not ours to judge.
    ours = "\n".join(
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("custom_components.recipe_library")
    )
    assert "Could not add 1 of 2 items to todo.shopping" in ours
    assert "Geheime Zutat" not in ours


async def test_the_command_needs_the_integration(
    hass: HomeAssistant, hass_ws_client
) -> None:
    entry = await setup_list(hass)
    client = await hass_ws_client(hass)
    entries = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_unload(entries[0].entry_id)
    del entry

    response = await call(client, "todo/add", items=ITEMS)

    # Unloading removes the store, the command stays registered.
    assert error_code(response) == "not_loaded"
