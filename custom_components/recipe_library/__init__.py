"""The Recipe Library integration.

A simple recipe library for Home Assistant: create recipes by hand or import
them from websites, videos, social media posts, text and photos, add a photo,
organise them with tags and browse them in a dashboard card.

The integration stores the recipes, offers a WebSocket API for the card and
serves and registers the card itself, so no separate card installation and no
manual dashboard resource are needed.
"""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import CARD_FILENAME, CARD_URL, DOMAIN, SIGNAL_CHANGED
from .storage import RecipeLibraryConfigEntry, RecipeStore
from .views import RecipeImageView
from .ws_api import async_register_commands

_LOGGER = logging.getLogger(__name__)

# Static paths and views cannot be unregistered, so they are registered once.
DATA_FRONTEND_REGISTERED: HassKey[bool] = HassKey(f"{DOMAIN}_frontend_registered")


async def _async_register_card(hass: HomeAssistant) -> str:
    """Serve the dashboard card and load it in the frontend. Returns its URL."""
    integration = await async_get_integration(hass, DOMAIN)
    # The version in the URL makes browsers fetch the new file after an update.
    url = f"{CARD_URL}?v={integration.version}"

    if not hass.data.get(DATA_FRONTEND_REGISTERED):
        card_file = Path(__file__).parent / "frontend" / CARD_FILENAME
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(card_file))]
        )
        hass.http.register_view(RecipeImageView())
        hass.data[DATA_FRONTEND_REGISTERED] = True

    frontend.add_extra_js_url(hass, url)
    return url


async def _async_options_updated(
    hass: HomeAssistant, entry: RecipeLibraryConfigEntry
) -> None:
    """Send the settings to the open cards again: the shopping list may be new.

    Nothing is reloaded, the other options are read when they are used.
    """
    async_dispatcher_send(hass, SIGNAL_CHANGED)


async def async_setup_entry(
    hass: HomeAssistant, entry: RecipeLibraryConfigEntry
) -> bool:
    """Set up Recipe Library from a config entry."""
    store = RecipeStore(hass)
    try:
        await store.async_load()
    except HomeAssistantError as err:
        # Carrying on with an empty library would overwrite the recipes on the
        # next save. Home Assistant tries again later instead.
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="storage_not_loaded"
        ) from err
    await store.async_cleanup_images()
    entry.runtime_data = store

    async_register_commands(hass)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    card_url = await _async_register_card(hass)
    entry.async_on_unload(lambda: frontend.remove_extra_js_url(hass, card_url))

    _LOGGER.debug("Recipe Library set up with %s", card_url)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: RecipeLibraryConfigEntry
) -> bool:
    """Unload a config entry."""
    # Delayed saves are written at shutdown, but not when only unloading.
    await entry.runtime_data.async_flush()
    return True
