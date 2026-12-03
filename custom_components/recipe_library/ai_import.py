"""Read recipes with an AI Task entity: text, pictures and web pages.

The provider is not fixed. Which AI Task entity does a job is chosen in the
options of the integration (see ``ai_settings``); without a choice the
preferred AI Task entity of Home Assistant is used.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import selector

from .ai_recipe import (
    FIELDS,
    KIND_IMAGE,
    KIND_TEXT,
    MAX_TEXT,
    TRANSLATED_FIELDS,
    AiFailedError,
    AiNoAttachmentsError,
    AiTimeoutError,
    AiUnavailableError,
    build_instructions,
    build_translation,
    draft_from_ai,
    draft_from_translation,
)
from .ai_settings import entity_for_job
from .const import CONF_AI_IMAGE, CONF_AI_TEXT, DOMAIN
from .library import IMAGE_NAME_RE, InvalidDataError, NotFoundError
from .storage import RecipeStore

_LOGGER = logging.getLogger(__name__)

AI_TIMEOUT = 120  # seconds; reading a picture can take a while
TASK_NAME = "Recipe Library import"
TRANSLATION_TASK_NAME = "Recipe Library translation"


def _options(hass: HomeAssistant) -> Mapping[str, Any]:
    """Return the options of the (single) config entry, read at use time."""
    entries = hass.config_entries.async_entries(DOMAIN)
    return entries[0].options if entries else {}


def preferred_entity(hass: HomeAssistant) -> str | None:
    """Return the preferred AI Task entity of Home Assistant, if there is one."""
    try:
        from homeassistant.components.ai_task.const import (  # noqa: PLC0415
            DATA_PREFERENCES,
        )

        entity_id = hass.data[DATA_PREFERENCES].gen_data_entity_id
    except (ImportError, KeyError, AttributeError):
        return None
    return entity_id if isinstance(entity_id, str) and entity_id else None


def ai_available(hass: HomeAssistant) -> bool:
    """Whether an AI Task entity can be used for texts.

    That is the case if AI Task is set up and the entity for texts is chosen
    in the options or Home Assistant has a preferred one. An entity that is
    chosen but cannot do the job is only found out when it is used.
    """
    return "ai_task" in hass.config.components and bool(
        entity_for_job(_options(hass), CONF_AI_TEXT) or preferred_entity(hass)
    )


def _structure(
    fields_of: tuple[tuple[str, str, bool, bool], ...] = FIELDS,
) -> vol.Schema:
    """Return the fields the AI is asked to fill in."""
    fields: dict[Any, Any] = {}
    for key, description, required, multiple in fields_of:
        marker = vol.Required if required else vol.Optional
        fields[marker(key, description=description)] = selector.TextSelector(
            selector.TextSelectorConfig(multiple=multiple)
        )
    return vol.Schema(fields, extra=vol.PREVENT_EXTRA)


def _classify(err: HomeAssistantError) -> Exception:
    """Turn an error of AI Task into one the card can explain."""
    message = str(err).lower()
    if "does not support attachments" in message:
        return AiNoAttachmentsError("the AI Task entity cannot read pictures")
    if (
        "preferred entity" in message
        or ("entity" in message and "not found" in message)
        or "does not support generating data" in message
    ):
        return AiUnavailableError("no usable AI Task entity")
    return AiFailedError("the AI could not read the recipe")


async def _async_generate(
    hass: HomeAssistant,
    *,
    job: str,
    task_name: str,
    instructions: str,
    structure: vol.Schema,
    attachments: list[dict[str, str]] | None = None,
    failure: str,
) -> Any:
    """Run a task on the AI Task entity of a job and return its data.

    Raises the errors with codes for the card: ``ai_unavailable``,
    ``ai_no_attachments``, ``ai_timeout`` and ``ai_failed``. ``failure`` says
    what the AI could not do, for the log.
    """
    # AI Task is optional. Look at what is loaded first: importing it in the
    # event loop is only harmless when Home Assistant has imported it already.
    if "ai_task" not in hass.config.components:
        raise AiUnavailableError("AI Task is not set up")
    from homeassistant.components import ai_task  # noqa: PLC0415

    try:
        async with asyncio.timeout(AI_TIMEOUT):
            result = await ai_task.async_generate_data(
                hass,
                task_name=task_name,
                entity_id=entity_for_job(_options(hass), job),
                instructions=instructions,
                structure=structure,
                attachments=attachments,
            )
    except TimeoutError as err:
        raise AiTimeoutError("the AI took too long") from err
    except HomeAssistantError as err:
        _LOGGER.warning("The AI Task could not %s: %s", failure, err)
        raise _classify(err) from err
    return result.data


async def async_read_recipe(
    hass: HomeAssistant,
    *,
    kind: str,
    text: str = "",
    image: str = "",
    source: str = "",
) -> dict[str, Any]:
    """Let an AI read a recipe and return it as a draft (nothing is saved).

    ``image`` is the file name of a stored picture that goes to the AI as an
    attachment. Raises ``LibraryError`` subclasses with codes for the card:
    ``ai_unavailable``, ``ai_no_attachments``, ``ai_timeout``, ``ai_failed``
    and ``no_recipe``.
    """
    attachments = (
        [{"media_content_id": f"media-source://{DOMAIN}/{image}"}] if image else None
    )
    data = await _async_generate(
        hass,
        job=CONF_AI_IMAGE if image else CONF_AI_TEXT,
        task_name=TASK_NAME,
        instructions=build_instructions(kind, text),
        structure=_structure(),
        attachments=attachments,
        failure="read the recipe",
    )
    return draft_from_ai(data, source)


async def async_import_text(
    hass: HomeAssistant, store: RecipeStore, text: str, image: str
) -> dict[str, Any]:
    """Return a recipe draft read from a pasted text and/or an uploaded picture.

    The picture is only read, it does not become the photo of the recipe.
    Releasing it is up to the caller (the card discards it afterwards).
    """
    text = text.strip()
    if len(text) > MAX_TEXT:
        raise InvalidDataError("the text is too long")
    if image:
        if not IMAGE_NAME_RE.match(image):
            raise InvalidDataError("not a valid picture")
        if not await hass.async_add_executor_job(store.images.exists, image):
            raise NotFoundError("the picture does not exist (any more)")
    elif not text:
        raise InvalidDataError("there is nothing to read")
    return await async_read_recipe(
        hass, kind=KIND_IMAGE if image else KIND_TEXT, text=text, image=image
    )


async def async_translate(
    hass: HomeAssistant, recipe: dict[str, Any], target: str
) -> dict[str, Any]:
    """Let an AI translate the text of a recipe into ``target`` (a language code).

    ``recipe`` is the text of the recipe (``clean_for_translation``). The
    answer has the translated fields, nothing is saved. It is treated like the
    answer of any import: shortened to the limits, shown only as a draft. Uses
    the entity for texts. Raises ``LibraryError`` subclasses with codes for the
    card: ``ai_unavailable``, ``ai_timeout`` and ``ai_failed``.
    """
    data = await _async_generate(
        hass,
        job=CONF_AI_TEXT,
        task_name=TRANSLATION_TASK_NAME,
        instructions=build_translation(recipe, target),
        structure=_structure(TRANSLATED_FIELDS),
        failure="translate the recipe",
    )
    return draft_from_translation(data, recipe)
