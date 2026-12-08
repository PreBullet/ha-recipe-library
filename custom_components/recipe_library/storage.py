"""Persistence of the recipe library."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import STORAGE_DIR, Store

from .const import (
    DOMAIN,
    IMAGE_CLEANUP_MIN_AGE,
    IMAGES_DIRNAME,
    MAX_PARALLEL_IMPORTS,
    SAVE_DELAY,
    SIGNAL_CHANGED,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .images import ImageStore
from .library import RecipeLibrary

_LOGGER = logging.getLogger(__name__)

type RecipeLibraryConfigEntry = ConfigEntry[RecipeStore]


class RecipeStore:
    """Holds the library in memory and keeps it in Home Assistant storage."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Create an empty store; call ``async_load`` before use."""
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, STORAGE_KEY, atomic_writes=True
        )
        self.library = RecipeLibrary()
        # Whether an empty library is known to be really empty (see async_load).
        self._empty_is_trusted = False
        self.images = ImageStore(Path(hass.config.path(STORAGE_DIR, IMAGES_DIRNAME)))
        # At most a few web imports run at the same time.
        self.import_slots = asyncio.Semaphore(MAX_PARALLEL_IMPORTS)

    async def async_load(self) -> None:
        """Load the library from storage."""
        stored = await self._store.async_load()
        self.library = RecipeLibrary(stored)
        # Home Assistant returns ``None`` if there is no data file yet and also
        # if the file was corrupt: it renames that file and starts over. Both
        # look like an empty library, but only a file that was read and says in
        # so many words that it has no recipes (an empty list, not a missing or
        # unreadable entry) shows that the library is empty.
        self._empty_is_trusted = stored is not None and stored.get("recipes") == []

    @callback
    def async_changed(self) -> None:
        """Persist shortly and tell all subscribed cards about the change."""
        self._store.async_delay_save(self.library.as_dict, SAVE_DELAY)
        async_dispatcher_send(self._hass, SIGNAL_CHANGED)

    async def async_flush(self) -> None:
        """Write the current state immediately (used when unloading)."""
        await self._store.async_save(self.library.as_dict())

    async def async_release_image(self, name: str) -> None:
        """Delete a photo file if no recipe uses it (any more)."""
        if name and not self.library.is_image_used(name):
            await self._hass.async_add_executor_job(self.images.delete, name)

    async def async_cleanup_images(self) -> None:
        """Delete old photo files that no recipe refers to.

        Only photos that no recipe uses, that are older than the grace period
        and that carry the name of a stored photo are deleted. An empty library
        is only cleaned up if it is known to be empty: without a data file, or
        with a file Home Assistant could not read, all photos may still belong
        to recipes that can be restored, so they are kept. The same goes for a
        library in which something stored could not be loaded (a recipe, or the
        photo reference of one): the photo of such a recipe looks unused.
        """
        if skipped := self.library.skipped_recipes:
            _LOGGER.warning(
                "Not cleaning up photos: %s stored recipe(s) "
                "could not be read completely",
                skipped,
            )
            return
        if not self._empty_is_trusted and not self.library.snapshot()["recipes"]:
            return
        await self._hass.async_add_executor_job(
            self.images.cleanup,
            self.library.used_images(),
            IMAGE_CLEANUP_MIN_AGE,
        )


@callback
def async_get_store(hass: HomeAssistant) -> RecipeStore | None:
    """Return the store of the loaded config entry, or ``None`` if there is none.

    The WebSocket commands, the photo view and the media source are registered
    once and outlive a config entry, so they look the store up when they are
    used. There is only one entry (a library per Home Assistant instance).
    """
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None
