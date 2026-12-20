"""Diagnostics of Recipe Library.

The download contains only numbers and whether a setting is chosen. It has no
recipe, no tag name, no entity id, no address and no API key, so it can be
attached to a bug report without a second look.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .ai_settings import gemini_api_key, gemini_model
from .const import AI_JOBS, CONF_LANGUAGE, CONF_TODO_LIST, DOMAIN
from .storage import RecipeLibraryConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: RecipeLibraryConfigEntry
) -> dict[str, Any]:
    """Return how big the library is and which settings are in use."""
    store = entry.runtime_data
    snapshot = store.library.snapshot()
    recipes = snapshot["recipes"]
    integration = await async_get_integration(hass, DOMAIN)

    return {
        "integration_version": str(integration.version),
        "library": {
            "recipes": len(recipes),
            "tags": len(snapshot["tags"]),
            "recipes_with_photo": sum(1 for recipe in recipes if recipe.get("image")),
            "photo_files": await hass.async_add_executor_job(store.images.count),
        },
        "settings": {
            # The language is a code like "de", the rest are entity ids that
            # are only reported as chosen or not.
            "language": entry.options.get(CONF_LANGUAGE),
            "shopping_list_chosen": bool(entry.options.get(CONF_TODO_LIST)),
            "ai_entities_chosen": {
                job: bool(entry.options.get(job)) for job in AI_JOBS
            },
            # Whether a key is saved, never the key itself.
            "gemini_key_saved": gemini_api_key(entry.options) is not None,
            "gemini_model": gemini_model(entry.options),
        },
    }
