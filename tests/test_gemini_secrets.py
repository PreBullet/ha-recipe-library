"""The API key never shows up anywhere it should not.

One fake key goes through every kind of success and failure. Afterwards
everything that could carry it is searched: the answers of the websocket API,
the log, the errors with their chain and traceback, the diagnostics, the data
the card gets and the options form.
"""

import json
import logging
import traceback
from pathlib import Path

import aiohttp
import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)

from custom_components.recipe_library import ai_video
from custom_components.recipe_library.ai_recipe import LibraryError
from custom_components.recipe_library.const import CONF_GEMINI_API_KEY

from .google_fake import TEST_KEY, Answer, FakeGoogle, failure, reply
from .serialization import form_fields
from .test_ai_settings import setup_entry
from .test_ai_video import (  # noqa: F401  (fixtures)
    ID,
    LINK,
    StubResponse,
    StubSession,
    stub_session,
    thumbnails,
    watch_page,
    youtube_page,
)
from .test_integration import call, subscribe

# What Google (or something in between) can answer, ending with an echo of the key.
OUTCOMES = [
    Answer(),
    Answer(400, failure("INVALID_ARGUMENT", 400, "API_KEY_INVALID")),
    Answer(401, failure("UNAUTHENTICATED", 401)),
    Answer(403, failure("PERMISSION_DENIED", 403)),
    Answer(404, failure("NOT_FOUND", 404)),
    Answer(429, failure("RESOURCE_EXHAUSTED", 429)),
    Answer(500, failure("INTERNAL", 500)),
    Answer(503, f"key={TEST_KEY}".encode()),
    Answer(307, b"", {"Location": f"http://127.0.0.1:1/?key={TEST_KEY}"}),
    Answer(200, reply(f"echo of the key {TEST_KEY}")),
    Answer(200, {"candidates": [{"finishReason": "SAFETY"}]}),
    Answer(200, f"not json but the key {TEST_KEY}".encode()),
]


async def test_the_key_is_nowhere_in_the_answers_the_log_or_the_data(
    hass: HomeAssistant,
    hass_ws_client,
    hass_client,
    thumbnails,  # noqa: F811
    youtube_page,  # noqa: F811
    google: FakeGoogle,
    caplog: pytest.LogCaptureFixture,
    image_dir: Path,
) -> None:
    caplog.set_level(logging.DEBUG)
    logging.getLogger("aiohttp").setLevel(logging.DEBUG)
    await thumbnails()
    entry = await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})
    client = await hass_ws_client(hass)
    seen: list[str] = []

    for outcome in OUTCOMES:
        google.queue(outcome, outcome)  # a temporary failure is tried twice
        response = await call(client, "import/url", url=LINK)
        seen.append(json.dumps(response))
        google.answers.clear()
    assert len(google.requests) >= len(OUTCOMES)

    # The key was sent, and only in the header.
    assert {r.headers["x-goog-api-key"] for r in google.requests} == {TEST_KEY}
    assert all(TEST_KEY.encode() not in r.raw for r in google.requests)
    assert all(TEST_KEY not in r.path for r in google.requests)

    seen.append(caplog.text)
    seen.append(
        json.dumps(await get_diagnostics_for_config_entry(hass, hass_client, entry))
    )
    snapshot = await subscribe(await hass_ws_client(hass))
    seen.append(json.dumps(snapshot))
    form = await hass.config_entries.options.async_init(entry.entry_id)
    seen.append(str(form))
    seen.append(json.dumps(form_fields(form["data_schema"])))
    seen.append(repr(entry.as_dict().get("options", {}).keys()))

    for text in seen:
        assert TEST_KEY not in text
        assert "secret detail" not in text


async def test_errors_carry_no_key_in_their_chain_or_traceback(
    hass: HomeAssistant,
    stub_session,  # noqa: F811
) -> None:
    class Leaky(aiohttp.ClientError):
        """Like the errors of the client: they hold the request with its key."""

        def __init__(self) -> None:
            super().__init__(
                f"request failed, headers {{'x-goog-api-key': '{TEST_KEY}'}}"
            )
            self.request_info = {"headers": {"x-goog-api-key": TEST_KEY}}

    await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})
    leaky = Leaky()
    stub_session(leaky, leaky)

    with pytest.raises(LibraryError) as caught:
        await ai_video.async_read_video(hass, ID)

    error = caught.value
    assert error.__cause__ is None
    assert error.__context__ is None  # nothing that points to the real error
    text = "".join(traceback.format_exception(error))
    assert TEST_KEY not in text
    assert TEST_KEY not in repr(error) + str(error) + str(error.args)


async def test_a_refused_key_is_not_in_the_log_even_when_google_echoes_it(
    hass: HomeAssistant,
    hass_ws_client,
    youtube_page,  # noqa: F811
    google: FakeGoogle,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    await setup_entry(hass, {CONF_GEMINI_API_KEY: TEST_KEY})
    google.default = Answer(400, failure("INVALID_ARGUMENT", 400, "API_KEY_INVALID"))
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert response["error"]["code"] == "gemini_key_invalid"
    assert TEST_KEY not in caplog.text
    # What is logged: the status and the words of Google, to find the cause.
    assert "HTTP 400 INVALID_ARGUMENT API_KEY_INVALID" in caplog.text
    assert "secret detail" not in caplog.text
