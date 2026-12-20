"""Let Google Gemini watch a YouTube video and read the recipe from it.

Home Assistant's AI Task only hands files to a provider, never a link, and
Gemini can only watch a YouTube video from its link. So for this one job the
request goes to the Gemini API directly, with an API key that the user has
saved in the options of the integration (see ``config_flow``). Nothing of any
other integration is used.

Google fetches the video itself, nothing is downloaded here. Only the plain
watch address of the video and the instructions (with the description of the
video, if it could be read) are sent.

The request is kept narrow on purpose:

* The address is fixed: HTTPS, the host of the Gemini API, and a model out of
  a short list. Nothing a user typed becomes part of it.
* The key travels in the ``x-goog-api-key`` header only, never in the address.
* Redirects are not followed, so the key can never reach another host.
* The answer is read in a size limit, and every part of it is checked.
* Errors are turned into codes that the card explains. Neither the key, nor the
  headers, nor the text of an error of Google is ever logged or passed on.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .ai_import import _options
from .ai_recipe import (
    KIND_VIDEO,
    AiFailedError,
    AiRateLimitedError,
    AiTimeoutError,
    GeminiKeyInvalidError,
    GeminiKeyMissingError,
    GeminiModelUnavailableError,
    VideoFailedError,
    build_instructions,
    draft_from_ai,
    parse_json_answer,
)
from .ai_settings import gemini_api_key, gemini_model
from .video import canonical_url

_LOGGER = logging.getLogger(__name__)

GEMINI_HOST = "generativelanguage.googleapis.com"
GEMINI_URL = f"https://{GEMINI_HOST}/v1beta/models/{{model}}:generateContent"
VIDEO_TIMEOUT = 180  # seconds for everything, retries included; long videos take time
MAX_RESPONSE = 1024 * 1024  # bytes; an answer with a recipe is a few kilobytes
RETRY_STATUSES = frozenset({500, 502, 503, 504})
RETRY_DELAY = 2.0  # seconds before the one retry of a temporary failure
ATTEMPTS = 2

# Words of the status and the reason that Google puts into an error. Only
# values of this shape are ever logged, never the message that comes with them.
_CODE_RE = re.compile(r"[A-Z][A-Z0-9_]{2,63}\Z")
_KEY_REASONS = frozenset({"API_KEY_INVALID", "API_KEY_EXPIRED", "API_KEY_NOT_FOUND"})


def gemini_credentials(hass: HomeAssistant) -> tuple[str, str]:
    """Return ``(API key, model)`` from the options.

    Raises ``GeminiKeyMissingError`` if there is no usable key. The options are
    read each time, so a new key or model is used at once.
    """
    options = _options(hass)
    key = gemini_api_key(options)
    if key is None:
        raise GeminiKeyMissingError("no Gemini API key is saved")
    return key, gemini_model(options)


def _error_words(payload: Any) -> tuple[str, str]:
    """Return ``(status, reason)`` of an error of Google, empty if unusual.

    Both are words in capitals, like ``INVALID_ARGUMENT`` and ``API_KEY_INVALID``.
    """
    error = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(error, dict):
        return "", ""
    status = error.get("status")
    status = status if isinstance(status, str) and _CODE_RE.match(status) else ""
    reason = ""
    details = error.get("details")
    for detail in details if isinstance(details, list) else ():
        value = detail.get("reason") if isinstance(detail, dict) else None
        if isinstance(value, str) and _CODE_RE.match(value):
            reason = value
            break
    return status, reason


def _classify(status: int, payload: Any) -> Exception:
    """Turn an HTTP error of the Gemini API into one the card can explain."""
    words, reason = _error_words(payload)
    _LOGGER.warning(
        "Gemini answered the video request with HTTP %s %s %s",
        status,
        words or "-",
        reason or "-",
    )
    if status in (401, 403) or reason in _KEY_REASONS:
        return GeminiKeyInvalidError("Google did not accept the API key")
    if status == 404:
        return GeminiModelUnavailableError("the model is not available")
    if status == 429 or words == "RESOURCE_EXHAUSTED":
        return AiRateLimitedError("the limit of the provider is reached")
    if status == 400 and words == "INVALID_ARGUMENT":
        return VideoFailedError("the video could not be read")
    return AiFailedError("the AI could not read the video")


async def _read_limited(response: aiohttp.ClientResponse) -> bytes:
    """Read the body of a response, but no more than ``MAX_RESPONSE`` bytes."""
    declared = response.content_length
    if declared is not None and declared > MAX_RESPONSE:
        raise AiFailedError("the answer is too large")
    data = bytearray()
    async for chunk in response.content.iter_chunked(64 * 1024):
        data += chunk
        if len(data) > MAX_RESPONSE:
            raise AiFailedError("the answer is too large")
    return bytes(data)


def _json(data: bytes) -> Any:
    """Return the JSON of a body, or ``None`` if it is none."""
    try:
        return json.loads(data)
    except ValueError:
        return None


async def _post(
    hass: HomeAssistant, key: str, model: str, body: dict[str, Any]
) -> dict[str, Any]:
    """Send the request and return the JSON object that Google answered with.

    A temporary failure (HTTP 500, 502, 503, 504 or a broken connection) is
    tried once more after a short wait, nothing else is repeated: a wrong key
    stays wrong. The caller sets the time limit for everything together.
    """
    session = async_get_clientsession(hass)
    url = GEMINI_URL.format(model=model)
    for attempt in range(ATTEMPTS):
        last = attempt == ATTEMPTS - 1
        broken = ""
        try:
            async with session.post(
                url,
                json=body,
                headers={"x-goog-api-key": key},
                allow_redirects=False,
            ) as response:
                status = response.status
                data = await _read_limited(response)
        except (aiohttp.ClientError, OSError) as err:
            # Only the kind of error is kept, not its text or the error itself:
            # errors of the client carry the request with its headers, and the
            # errors raised below must not point to them.
            broken = type(err).__name__
        if broken:
            _LOGGER.warning("Gemini could not be reached: %s", broken)
            if last:
                raise AiFailedError("Gemini could not be reached")
        else:
            payload = _json(data)
            if status == 200:
                if not isinstance(payload, dict):
                    raise AiFailedError("the answer of Gemini is not JSON")
                return payload
            if status not in RETRY_STATUSES or last:
                raise _classify(status, payload)
            _LOGGER.info("Gemini answered with HTTP %s, trying once more", status)
        await asyncio.sleep(RETRY_DELAY)
    raise AiFailedError("the AI could not read the video")  # pragma: no cover


def _answer_text(payload: dict[str, Any]) -> str:
    """Return the text of the first answer, after checking its structure.

    Raises ``VideoFailedError`` if the request or the answer was blocked or
    there is no text, and ``AiFailedError`` if the answer was cut off.
    """
    feedback = payload.get("promptFeedback")
    if isinstance(feedback, dict) and feedback.get("blockReason"):
        raise VideoFailedError("Google refused the request")
    candidates = payload.get("candidates")
    candidate = candidates[0] if isinstance(candidates, list) and candidates else None
    if not isinstance(candidate, dict):
        raise VideoFailedError("the AI did not answer")
    finish = candidate.get("finishReason")
    if finish == "MAX_TOKENS":
        raise AiFailedError("the answer was cut off")
    if finish not in (None, "STOP", "FINISH_REASON_UNSPECIFIED"):
        raise VideoFailedError("the answer was blocked")
    content = candidate.get("content")
    parts = content.get("parts") if isinstance(content, dict) else None
    texts = []
    for part in parts if isinstance(parts, list) else ():
        # Models that think put their thoughts into parts of their own.
        if (
            isinstance(part, dict)
            and isinstance(part.get("text"), str)
            and not part.get("thought")
        ):
            texts.append(part["text"])
    text = "".join(texts)
    if not text.strip():
        raise VideoFailedError("the AI did not answer")
    return text


async def async_read_video(
    hass: HomeAssistant, video_id: str, description: str = ""
) -> dict[str, Any]:
    """Let Gemini watch a YouTube video and return the recipe as a draft.

    The description of the video, if there is one, goes along as text: Gemini
    only gets picture and sound of a video, and many cooks list the amounts
    only in the description. Nothing is saved. Raises ``LibraryError``
    subclasses with codes for the card: ``gemini_key_missing``,
    ``gemini_key_invalid``, ``gemini_model_unavailable``, ``ai_rate_limited``,
    ``video_failed``, ``ai_timeout``, ``ai_failed`` and ``no_recipe``.
    """
    key, model = gemini_credentials(hass)
    url = canonical_url(video_id)
    # The video comes first, the text after it, as Google recommends. No media
    # type is given: for a YouTube address Google documents the link only.
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"fileData": {"fileUri": url}},
                    {"text": build_instructions(KIND_VIDEO, description)},
                ],
            }
        ]
    }
    try:
        async with asyncio.timeout(VIDEO_TIMEOUT):
            payload = await _post(hass, key, model, body)
    except TimeoutError:
        raise AiTimeoutError("the AI took too long") from None
    return draft_from_ai(parse_json_answer(_answer_text(payload)), url)
