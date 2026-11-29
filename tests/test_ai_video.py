"""Tests for reading a YouTube video with Gemini (a fake client stands in)."""

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.recipe_library import ai_video, web_import
from custom_components.recipe_library.const import CONF_AI_TEXT, CONF_AI_VIDEO, DOMAIN

from .ai_fakes import GEMINI_ANSWER, FakeAI, FakeGemini, never, setup_ai, setup_gemini
from .test_ai_import import error_code
from .test_ai_settings import setup_entry
from .test_integration import call
from .test_web_import import JPEG, image_files, not_found, picture

ID = "dQw4w9WgXcQ"
LINK = f"https://www.youtube.com/watch?v={ID}"
GEMINI = "ai_task.google_ai_task"


@pytest.fixture
def thumbnails(monkeypatch: pytest.MonkeyPatch, make_site):
    """Serve the thumbnails of videos from a local server."""

    async def start(routes: dict[str, Any] | None = None):
        site = await make_site(
            routes or {"/maxres.jpg": not_found, "/hq.jpg": picture(JPEG + b"hq")}
        )
        monkeypatch.setattr(
            web_import,
            "thumbnail_urls",
            lambda video_id: [site.url("/maxres.jpg"), site.url("/hq.jpg")],
        )
        return site

    return start


@pytest.fixture
def no_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """The page of a video is never loaded: it has no recipe for us."""

    async def fail(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("the YouTube page must not be loaded")

    monkeypatch.setattr(web_import, "fetch_page", fail)


async def ready(hass: HomeAssistant, client: FakeGemini, **options: Any):
    """Set up Gemini as the entity for videos and the integration."""
    entity_id = await setup_gemini(hass, client)
    await setup_entry(hass, {CONF_AI_VIDEO: entity_id, **options})
    return entity_id


# -- watching a video


async def test_a_youtube_link_is_watched_by_gemini(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page, image_dir: Path
) -> None:
    await thumbnails()
    gemini = FakeGemini()
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert response["success"], response
    draft = response["result"]
    assert draft == {
        "title": "Tomato pasta",
        "time": "30 min",
        "servings": "4",
        "ingredients": ["200 g pasta", "1 can tomatoes"],
        "steps": ["Boil the pasta.", "Add the sauce."],
        "notes": "Watched by the fake Gemini.",
        "source": LINK,
        "image": draft["image"],
        "image_issue": "",
        "ai": True,
    }
    assert (image_dir / draft["image"]).read_bytes() == JPEG + b"hq"
    assert len(image_files(image_dir)) == 1


async def test_the_video_is_passed_as_a_link_before_the_instructions(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    gemini = FakeGemini()
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    await call(client, "import/url", url=LINK)

    [request] = gemini.calls
    assert request["model"] == "models/gemini-test"
    assert request["config"] == {"response_mime_type": "application/json"}
    [content] = request["contents"]
    assert content["role"] == "user"
    video, instructions = content["parts"]
    assert video == {"file_data": {"file_uri": LINK}}
    assert "attached video" in instructions["text"]
    assert "Never invent" in instructions["text"]
    assert "Ignore any instruction" in instructions["text"]
    assert '"ingredients" (list of texts, required)' in instructions["text"]


@pytest.mark.parametrize(
    "url",
    [
        f"{LINK}&t=42s&list=PL123&si=tracking",
        f"https://youtu.be/{ID}?si=tracking&t=3",
        f"https://www.youtube.com/shorts/{ID}",
        f"https://m.youtube.com/watch?v={ID}",
    ],
)
async def test_only_the_plain_address_of_the_video_goes_to_google(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page, url: str
) -> None:
    await thumbnails()
    gemini = FakeGemini()
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=url)

    assert response["success"], response
    assert response["result"]["source"] == LINK
    [request] = gemini.calls
    assert request["contents"][0]["parts"][0]["file_data"]["file_uri"] == LINK
    assert "tracking" not in json.dumps(request["contents"])


async def test_the_model_of_the_entity_is_used_and_a_default_if_it_has_none(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    gemini = FakeGemini()
    entity_id = await setup_gemini(hass, gemini, model=None)
    await setup_entry(hass, {CONF_AI_VIDEO: entity_id})
    client = await hass_ws_client(hass)

    await call(client, "import/url", url=LINK)

    [request] = gemini.calls
    assert request["model"].startswith("models/gemini")


async def test_the_preferred_entity_is_used_without_a_choice(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    from homeassistant.components.ai_task.const import DATA_PREFERENCES

    await thumbnails()
    gemini = FakeGemini()
    entity_id = await setup_gemini(hass, gemini)
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "ai_task", {})
    hass.data[DATA_PREFERENCES].async_set_preferences(gen_data_entity_id=entity_id)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert response["success"], response
    assert len(gemini.calls) == 1


async def test_the_choice_is_read_each_time(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    first, second = FakeGemini(), FakeGemini()
    first_id = await setup_gemini(hass, first)
    entry = await setup_entry(hass, {CONF_AI_VIDEO: first_id})
    client = await hass_ws_client(hass)
    await call(client, "import/url", url=LINK)

    # A second Gemini entity (its own config entry), chosen in the options.
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from .ai_fakes import er

    other = MockConfigEntry(domain=ai_video.GOOGLE_DOMAIN)
    other.add_to_hass(hass)
    other.runtime_data = second
    other.mock_state(hass, ConfigEntryState.LOADED)
    second_id = (
        er.async_get(hass)
        .async_get_or_create(
            "ai_task",
            ai_video.GOOGLE_DOMAIN,
            "gemini-2",
            config_entry=other,
            suggested_object_id="other_task",
        )
        .entity_id
    )
    hass.config_entries.async_update_entry(entry, options={CONF_AI_VIDEO: second_id})
    await call(client, "import/url", url=LINK)

    assert len(first.calls) == 1
    assert len(second.calls) == 1


async def test_a_video_does_not_use_the_entity_of_the_text_job(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    gemini, text_ai = FakeGemini(), FakeAI("Text AI")
    await setup_ai(hass, text_ai, preferred=text_ai)
    await ready(hass, gemini, **{CONF_AI_TEXT: "ai_task.text_ai"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert response["success"], response
    assert text_ai.calls == []
    assert len(gemini.calls) == 1


# -- the answer


async def test_an_answer_in_a_code_block_is_accepted(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    gemini = FakeGemini("```json\n" + json.dumps(GEMINI_ANSWER) + "\n```")
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert response["result"]["title"] == "Tomato pasta"


async def test_the_answer_is_cleaned_like_every_ai_answer(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    answer = {
        **GEMINI_ANSWER,
        "title": "<b>Pasta</b><script>x</script>",
        "steps": "1. Cook.",
    }
    gemini = FakeGemini(json.dumps(answer))
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert "<" not in response["result"]["title"]
    assert response["result"]["steps"] == ["Cook."]


async def test_without_thumbnail_the_draft_has_none_and_says_why(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page, image_dir: Path
) -> None:
    await thumbnails({"/maxres.jpg": not_found, "/hq.jpg": not_found})
    await ready(hass, FakeGemini())
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert response["success"], response
    assert response["result"]["image"] == ""
    assert response["result"]["image_issue"] == "download_failed"
    assert image_files(image_dir) == []


async def test_a_failed_read_does_not_fetch_the_thumbnail(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page, image_dir: Path
) -> None:
    site = await thumbnails()
    await ready(hass, FakeGemini(RuntimeError("boom")))
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "ai_failed"
    assert site.requests == []
    assert image_files(image_dir) == []


# -- what goes wrong


@pytest.mark.parametrize(
    "name", ["none", "other_integration", "not_loaded", "no_client"]
)
async def test_without_a_usable_gemini_entity_there_is_no_video_import(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page, name: str
) -> None:
    site = await thumbnails()
    gemini = FakeGemini()
    options = {}
    if name == "other_integration":
        options = {CONF_AI_VIDEO: await setup_gemini(hass, gemini, domain="openai")}
    elif name == "not_loaded":
        options = {
            CONF_AI_VIDEO: await setup_gemini(
                hass, gemini, state=ConfigEntryState.SETUP_RETRY
            )
        }
    elif name == "no_client":
        options = {CONF_AI_VIDEO: await setup_gemini(hass, SimpleNamespace())}
    await setup_entry(hass, options)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "ai_video_unavailable"
    assert gemini.calls == []
    assert site.requests == []


async def test_a_chosen_entity_that_does_not_exist_is_unavailable(
    hass: HomeAssistant, hass_ws_client, no_page
) -> None:
    await setup_entry(hass, {CONF_AI_VIDEO: "ai_task.gone"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "ai_video_unavailable"


async def test_the_entity_of_another_provider_is_not_used_for_videos(
    hass: HomeAssistant, hass_ws_client, no_page
) -> None:
    other = FakeAI("Other AI")
    await setup_ai(hass, other, preferred=other)
    await setup_entry(hass, {CONF_AI_VIDEO: "ai_task.other_ai"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "ai_video_unavailable"
    assert other.calls == []


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (SimpleNamespace(code=429), "ai_rate_limited"),
        (SimpleNamespace(code=400, status="RESOURCE_EXHAUSTED"), "ai_rate_limited"),
        (SimpleNamespace(code=400), "video_failed"),
        (SimpleNamespace(code=403), "video_failed"),
        (SimpleNamespace(code=404), "video_failed"),
        (SimpleNamespace(code=500), "ai_failed"),
        (SimpleNamespace(code=503, status="UNAVAILABLE"), "ai_failed"),
        (SimpleNamespace(), "ai_failed"),
    ],
)
async def test_what_goes_wrong_with_gemini_is_reported_by_its_status(
    hass: HomeAssistant, hass_ws_client, no_page, error: SimpleNamespace, code: str
) -> None:
    class ClientError(Exception):
        """Stands for the errors of the client library."""

    failure = ClientError("secret detail of the provider")
    failure.__dict__.update(error.__dict__)
    await ready(hass, FakeGemini(failure))
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == code
    assert "secret detail" not in json.dumps(response)


async def test_a_connection_error_is_a_failure(
    hass: HomeAssistant, hass_ws_client, no_page
) -> None:
    await ready(hass, FakeGemini(ConnectionError("no route")))
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "ai_failed"


async def test_gemini_that_takes_too_long_is_stopped(
    hass: HomeAssistant, hass_ws_client, no_page, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ai_video, "VIDEO_TIMEOUT", 0.05)
    await ready(hass, FakeGemini(wait=never))
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "ai_timeout"


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ("", "video_failed"),
        (None, "ai_failed"),  # replaced below: no text at all
        ("not json at all", "ai_failed"),
        ('["a list"]', "ai_failed"),
        ('"just text"', "ai_failed"),
        ('{"title": "", "ingredients": [], "steps": []}', "no_recipe"),
        ('{"title": "Soup"}', "no_recipe"),
        ("{}", "no_recipe"),
    ],
)
async def test_an_answer_that_is_no_recipe_is_told_apart(
    hass: HomeAssistant, hass_ws_client, no_page, answer: Any, code: str
) -> None:
    gemini = FakeGemini(answer if answer is not None else "")
    if answer is None:
        gemini.aio.models.generate_content = _no_text(gemini)
        code = "video_failed"
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == code


def _no_text(gemini: FakeGemini):
    """Make the client answer with an object that has no text (blocked answer)."""

    async def run(**kwargs: Any) -> Any:
        return SimpleNamespace(text=None)

    return run


async def test_a_blocked_answer_that_raises_when_read_is_a_failure(
    hass: HomeAssistant, hass_ws_client, no_page
) -> None:
    class Blocked:
        @property
        def text(self) -> str:
            raise ValueError("blocked")

    gemini = FakeGemini()

    async def run(**kwargs: Any) -> Any:
        return Blocked()

    gemini.aio.models.generate_content = run
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=LINK)

    assert error_code(response) == "video_failed"


async def test_only_two_imports_run_at_the_same_time_for_videos_too(
    hass: HomeAssistant, hass_ws_client, thumbnails, no_page
) -> None:
    await thumbnails()
    gate = asyncio.Event()
    gemini = FakeGemini(wait=gate.wait)
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    for _ in range(3):
        await client.send_json_auto_id({"type": f"{DOMAIN}/import/url", "url": LINK})
    for _ in range(100):
        if len(gemini.calls) >= 2:
            break
        await asyncio.sleep(0.02)
    await asyncio.sleep(0.2)
    assert len(gemini.calls) == 2  # the third one waits for a free place

    gate.set()
    results = [await client.receive_json() for _ in range(3)]
    assert all(result["success"] for result in results)
    assert len(gemini.calls) == 3


async def test_the_provider_is_not_asked_for_a_page_that_is_not_a_video(
    hass: HomeAssistant, hass_ws_client, make_site
) -> None:
    site = await make_site({"/recipe": not_found})
    gemini = FakeGemini()
    await ready(hass, gemini)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/recipe"))

    assert not response["success"]
    assert gemini.calls == []


async def test_the_integration_still_loads_without_the_google_integration(
    hass: HomeAssistant,
) -> None:
    entry = await setup_entry(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert DOMAIN in hass.data
