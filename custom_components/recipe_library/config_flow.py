"""Config flow for Recipe Library: one-step setup and the AI settings."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .ai_settings import gemini_model, valid_api_key
from .const import (
    CONF_AI_IMAGE,
    CONF_AI_TEXT,
    CONF_GEMINI_API_KEY,
    CONF_GEMINI_MODEL,
    CONF_GEMINI_REMOVE_KEY,
    CONF_LANGUAGE,
    CONF_TODO_LIST,
    DOMAIN,
    GEMINI_MODELS,
    NAME,
)


def _ai_task_selector() -> selector.EntitySelector:
    """Pick one AI Task entity.

    The list is not narrowed by the features of the entities. That filter makes
    Home Assistant import the ai_task component, which needs the packages of
    the conversation integration and is therefore not available on every
    installation. An entity that cannot do a job is reported when it is used.
    """
    # "domain" is checked by the backend too, a "filter" would only affect the UI.
    return selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task"))


def _todo_list_selector() -> selector.EntitySelector:
    """Pick one to-do list that can take new items.

    The domain has to be part of the filter, not a setting of its own: as soon
    as a selector has a filter, the Home Assistant frontend ignores a ``domain``
    next to it and would offer every entity that supports the feature, lights
    and all. The filter only narrows the choice in the form; a list that cannot
    take items is reported when it is used.
    """
    return selector.EntitySelector(
        selector.EntitySelectorConfig(
            filter=selector.EntityFilterSelectorConfig(
                domain="todo",
                supported_features=["todo.TodoListEntityFeature.CREATE_TODO_ITEM"],
            )
        )
    )


def _settings_schema() -> vol.Schema:
    """Return the settings form.

    The preferred language, the to-do list for the shopping list, the AI Task
    entities and the Gemini settings for YouTube videos.
    """
    return vol.Schema(
        {
            vol.Optional(CONF_LANGUAGE): selector.LanguageSelector(
                selector.LanguageSelectorConfig(native_name=True)
            ),
            vol.Optional(CONF_TODO_LIST): _todo_list_selector(),
            vol.Optional(CONF_AI_TEXT): _ai_task_selector(),
            vol.Optional(CONF_AI_IMAGE): _ai_task_selector(),
            vol.Optional(CONF_GEMINI_API_KEY): selector.TextSelector(
                selector.TextSelectorConfig(
                    type=selector.TextSelectorType.PASSWORD,
                    autocomplete="off",
                )
            ),
            vol.Optional(CONF_GEMINI_MODEL): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=list(GEMINI_MODELS),
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(CONF_GEMINI_REMOVE_KEY): selector.BooleanSelector(),
        }
    )


class RecipeLibraryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow: one confirmation step."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow (the Configure button of the integration)."""
        return RecipeLibraryOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to confirm the setup."""
        # One library per Home Assistant instance.
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(title=NAME, data={})

        # No fields: the form only shows the description and a submit button.
        return self.async_show_form(step_id="user")


class RecipeLibraryOptionsFlow(OptionsFlow):
    """Choose the preferred language, the shopping list, the AI Task entities
    and the Gemini settings for YouTube videos.

    The choices are read when they are used, so they can be changed at any time
    without reloading the integration. Open cards learn about a new shopping
    list at once (see ``__init__``).

    The saved Gemini API key is never put into the form again. An empty key
    field keeps it, a new key replaces it and the switch removes it, so saving
    other settings can never lose it. The key is stored in the options of the
    config entry as plain text, like the other settings of an integration.
    """

    def _suggestions(self) -> dict[str, Any]:
        """Return the saved settings that the form shows, without the key."""
        suggested = {
            name: value
            for name, value in self.config_entry.options.items()
            if name != CONF_GEMINI_API_KEY
        }
        if CONF_GEMINI_MODEL in suggested:
            # A model that is no longer on the list would not be selectable.
            suggested[CONF_GEMINI_MODEL] = gemini_model(suggested)
        return suggested

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the settings and store them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            # A cleared field is missing from the input, so "nothing chosen"
            # is simply not stored and means Home Assistant's default.
            options = dict(user_input)
            new_key = str(options.pop(CONF_GEMINI_API_KEY, "") or "").strip()
            remove = bool(options.pop(CONF_GEMINI_REMOVE_KEY, False))
            if new_key and not valid_api_key(new_key):
                errors[CONF_GEMINI_API_KEY] = "invalid_api_key"
            elif new_key and remove:
                errors[CONF_GEMINI_REMOVE_KEY] = "key_and_remove"
            if not errors:
                saved = self.config_entry.options.get(CONF_GEMINI_API_KEY)
                key = new_key or (None if remove else saved)
                if key:
                    options[CONF_GEMINI_API_KEY] = key
                return self.async_create_entry(data=options)
            # The form is shown again with what was typed, but not the key.
            suggested = {
                name: value
                for name, value in user_input.items()
                if name not in (CONF_GEMINI_API_KEY, CONF_GEMINI_REMOVE_KEY)
            }
        else:
            suggested = self._suggestions()

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _settings_schema(), suggested
            ),
            errors=errors,
        )
