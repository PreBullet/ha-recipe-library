"""Let Google Gemini watch a YouTube video and read the recipe from it.

Home Assistant's AI Task only hands files to a provider, never a link, and
Gemini can only watch a YouTube video from its link. So for this one job the
request goes to Gemini directly, through the client that the Google Generative
AI integration of Home Assistant has set up (its API key is never touched).
That client is an internal object of the other integration, not a public
interface, so everything about it is checked and anything unexpected ends in
``AiVideoUnavailableError``, which the card explains.

Google fetches the video itself, nothing is downloaded here. Only the plain
watch address of the video and the instructions are sent.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .ai_import import _options
from .ai_recipe import (
    KIND_VIDEO,
    AiFailedError,
    AiRateLimitedError,
    AiTimeoutError,
    AiVideoUnavailableError,
    VideoFailedError,
    build_instructions,
    draft_from_ai,
    parse_json_answer,
)
from .ai_settings import entity_for_job
from .const import CONF_AI_VIDEO
from .video import canonical_url

_LOGGER = logging.getLogger(__name__)

GOOGLE_DOMAIN = "google_generative_ai_conversation"
# Only used if neither the entity nor the Google integration names a model.
FALLBACK_MODEL = "models/gemini-2.5-flash"
VIDEO_TIMEOUT = 180  # seconds; watching a long video takes a while


def _preferred_entity(hass: HomeAssistant) -> str | None:
    """Return the preferred AI Task entity of Home Assistant, if there is one."""
    try:
        from homeassistant.components.ai_task.const import (  # noqa: PLC0415
            DATA_PREFERENCES,
        )

        entity_id = hass.data[DATA_PREFERENCES].gen_data_entity_id
    except (ImportError, KeyError, AttributeError):
        return None
    return entity_id if isinstance(entity_id, str) and entity_id else None


def _default_model() -> str:
    """Return the model the Google integration uses when nothing is chosen."""
    try:
        from homeassistant.components.google_generative_ai_conversation.const import (  # noqa: PLC0415, E501
            RECOMMENDED_CHAT_MODEL,
        )
    except ImportError:
        return FALLBACK_MODEL
    return str(RECOMMENDED_CHAT_MODEL)


def gemini_client(hass: HomeAssistant) -> tuple[Any, str]:
    """Return ``(models interface of the client, model name)`` of the entity.

    The entity of the job *Videos* (or the preferred one of Home Assistant)
    has to belong to the Google Generative AI integration.
    """
    entity_id = entity_for_job(_options(hass), CONF_AI_VIDEO) or _preferred_entity(hass)
    entity = er.async_get(hass).async_get(entity_id) if entity_id else None
    if entity is None or entity.platform != GOOGLE_DOMAIN or not entity.config_entry_id:
        raise AiVideoUnavailableError("the entity for videos is not a Gemini entity")
    entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if entry is None or entry.state is not ConfigEntryState.LOADED:
        raise AiVideoUnavailableError("the Gemini integration is not loaded")
    client = getattr(entry, "runtime_data", None)
    models = getattr(getattr(client, "aio", None), "models", None)
    if not callable(getattr(models, "generate_content", None)):
        raise AiVideoUnavailableError("the Gemini client cannot be used")
    subentry = entry.subentries.get(entity.config_subentry_id or "")
    model = (subentry.data.get("chat_model") if subentry else None) or _default_model()
    return models, str(model)


def _classify(err: Exception) -> Exception:
    """Turn an error of the Gemini client into one the card can explain.

    The client raises errors of its own library, which is not imported here, so
    they are told apart by the HTTP status they carry.
    """
    code = getattr(err, "code", None)
    status = str(getattr(err, "status", "") or "").upper()
    if code == 429 or status == "RESOURCE_EXHAUSTED":
        return AiRateLimitedError("the limit of the provider is reached")
    if code in (400, 403, 404):
        return VideoFailedError("the video could not be read")
    return AiFailedError("the AI could not read the video")


async def async_read_video(
    hass: HomeAssistant, video_id: str, description: str = ""
) -> dict[str, Any]:
    """Let Gemini watch a YouTube video and return the recipe as a draft.

    The description of the video, if there is one, goes along as text: Gemini
    only gets picture and sound of a video, and many cooks list the amounts
    only in the description. Nothing is saved. Raises ``LibraryError``
    subclasses with codes for the card: ``ai_video_unavailable``,
    ``ai_rate_limited``, ``video_failed``, ``ai_timeout``, ``ai_failed`` and
    ``no_recipe``.
    """
    models, model = gemini_client(hass)
    url = canonical_url(video_id)
    # The video comes first, the text after it, as Google recommends.
    contents = [
        {
            "role": "user",
            "parts": [
                {"file_data": {"file_uri": url}},
                {"text": build_instructions(KIND_VIDEO, description)},
            ],
        }
    ]
    try:
        async with asyncio.timeout(VIDEO_TIMEOUT):
            response = await models.generate_content(
                model=model,
                contents=contents,
                config={"response_mime_type": "application/json"},
            )
    except TimeoutError as err:
        raise AiTimeoutError("the AI took too long") from err
    except Exception as err:  # noqa: BLE001 - the errors of the client library
        _LOGGER.warning("Gemini could not read the video %s: %s", video_id, err)
        raise _classify(err) from err
    try:
        answer = response.text
    except (AttributeError, ValueError):
        answer = None
    if not answer:
        # Nothing came back, for example because the answer was blocked.
        raise VideoFailedError("the AI did not answer")
    return draft_from_ai(parse_json_answer(answer), url)
