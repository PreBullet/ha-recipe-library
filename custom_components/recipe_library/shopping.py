"""Send the ingredients of a recipe to a to-do list.

The to-do list is chosen in the options of the integration. The card never
names a list, it only sends the ingredients: they always go to the chosen list,
so the command cannot be used to write to any other to-do list.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .ai_import import _options
from .const import CONF_TODO_LIST
from .library import MAX_LINE, MAX_LINES, InvalidDataError, LibraryError, LimitError

_LOGGER = logging.getLogger(__name__)

ADD_TIMEOUT = 20  # seconds for one item; a list in the cloud can be slow


class TodoNotConfiguredError(LibraryError):
    """No to-do list is chosen in the options."""

    code = "todo_not_configured"


class TodoUnavailableError(LibraryError):
    """The chosen to-do list does not exist (any more) or is not available."""

    code = "todo_unavailable"


class TodoFailedError(LibraryError):
    """The to-do list did not take any of the items."""

    code = "todo_failed"


def todo_list(options: Mapping[str, Any]) -> str | None:
    """Return the to-do list chosen in the options, or ``None`` for no choice."""
    value = options.get(CONF_TODO_LIST)
    # Only a to-do list counts: the form offers nothing else, but options can be
    # edited elsewhere, and the card must not send ingredients to a light.
    return value if isinstance(value, str) and value.startswith("todo.") else None


def settings(hass: HomeAssistant) -> dict[str, Any]:
    """Return the settings the card needs: ``{"todo_list": entity id or None}``."""
    return {"todo_list": todo_list(_options(hass))}


def configured_list(hass: HomeAssistant) -> str:
    """Return the chosen to-do list or raise ``TodoNotConfiguredError``."""
    entity_id = todo_list(_options(hass))
    if entity_id is None:
        raise TodoNotConfiguredError("no shopping list is chosen in the settings")
    return entity_id


def clean_items(items: Any) -> list[str]:
    """Return the items to add: trimmed, on one line each, without empty ones.

    Raises ``InvalidDataError`` if there is nothing to add or an item is too
    long and ``LimitError`` if there are more than a recipe can have.
    """
    if not isinstance(items, (list, tuple)):
        raise InvalidDataError("items must be a list")
    cleaned = []
    for item in items:
        if not isinstance(item, str):
            raise InvalidDataError("an item must be text")
        text = " ".join(item.split())
        if len(text) > MAX_LINE:
            raise InvalidDataError(f"an item is too long (max {MAX_LINE} characters)")
        if text:
            cleaned.append(text)
    if not cleaned:
        raise InvalidDataError("there is nothing to add")
    if len(cleaned) > MAX_LINES:
        raise LimitError(f"too many items (max {MAX_LINES})")
    return cleaned


async def async_add_items(
    hass: HomeAssistant,
    entity_id: str,
    items: list[str],
    context: Context | None = None,
) -> dict[str, Any]:
    """Add the items to the to-do list one by one, in the given order.

    An item that the list refuses does not stop the others. Returns
    ``{"added": <count>, "failed": [<items the list did not take>]}`` and raises
    ``TodoUnavailableError`` if the list is not there and ``TodoFailedError``
    if it took none of the items.
    """
    state = hass.states.get(entity_id)
    if state is None or state.state == STATE_UNAVAILABLE:
        raise TodoUnavailableError(f"{entity_id} is not available")

    failed: list[str] = []
    last_error: Exception | None = None
    for item in items:
        try:
            async with asyncio.timeout(ADD_TIMEOUT):
                await hass.services.async_call(
                    "todo",
                    "add_item",
                    {"entity_id": entity_id, "item": item},
                    blocking=True,
                    context=context,
                )
        except (HomeAssistantError, TimeoutError) as err:
            _LOGGER.debug("Could not add an item to %s: %r", entity_id, err)
            failed.append(item)
            last_error = err
    if failed:
        _LOGGER.warning(
            "Could not add %d of %d items to %s (last error: %r)",
            len(failed),
            len(items),
            entity_id,
            last_error,
        )
    if len(failed) == len(items):
        raise TodoFailedError(f"{entity_id} did not take any item")
    return {"added": len(items) - len(failed), "failed": failed}
