"""Tests for reading recipes with an AI Task entity (on the real AI Task)."""

import asyncio
import base64
import json
from pathlib import Path

import pytest
from aiohttp import web
from homeassistant.components import media_source
from homeassistant.components.media_source import Unresolvable
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm
from homeassistant.setup import async_setup_component
from voluptuous_openapi import convert

from custom_components.recipe_library import ai_import
from custom_components.recipe_library.ai_recipe import MAX_TEXT
from custom_components.recipe_library.const import CONF_AI_IMAGE, CONF_AI_TEXT, DOMAIN
from custom_components.recipe_library.storage import async_get_store

from .ai_fakes import RECIPE, FakeAI, never, setup_ai
from .test_ai_settings import setup_entry
from .test_integration import call, subscribe
from .test_web_import import JPEG, image_files, picture, recipe_page

PAGE_JPEG = JPEG + b"page"


async def upload(client, data: bytes = JPEG) -> str:
    """Upload a picture and return its file name."""
    response = await call(client, "image/upload", data=base64.b64encode(data).decode())
    assert response["success"], response
    return response["result"]["image"]


def error_code(response: dict) -> str:
    assert not response["success"], response
    return response["error"]["code"]


BODY = (
    "<h1>Tomato pasta</h1><p>200 g pasta</p>"
    "<p>Cook the pasta in salted water until al dente, then stir in the sauce.</p>"
)


def plain_page(body: str = BODY, head: str = ""):
    async def handler(request: web.Request) -> web.Response:
        html = f"<html><head><title>Dish</title>{head}</head><body>{body}</body></html>"
        return web.Response(text=html, content_type="text/html")

    return handler


# -- what the provider is given


def test_the_structure_is_understood_by_the_providers() -> None:
    # Providers convert it like this (llm.selector_serializer).
    schema = convert(ai_import._structure(), custom_serializer=llm.selector_serializer)

    assert schema["required"] == ["title", "ingredients", "steps"]
    assert set(schema["properties"]) == {
        "title",
        "ingredients",
        "steps",
        "time",
        "servings",
        "notes",
        "language",
    }
    assert schema["properties"]["title"]["type"] == "string"
    assert schema["properties"]["steps"] == {
        "type": "array",
        "items": {"type": "string"},
        "description": schema["properties"]["steps"]["description"],
    }
    assert all(p["description"] for p in schema["properties"].values())


# -- a pasted text


async def test_a_text_is_read_by_the_preferred_entity(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Preferred AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)
    before = await subscribe(client)

    response = await call(
        client, "import/text", text="  Boil 200 g pasta. Add the sauce.  "
    )

    assert response["success"], response
    assert response["result"] == {
        "title": "Tomato pasta",
        "time": "30 min",
        "servings": "4",
        "ingredients": ["200 g pasta", "1 can tomatoes"],
        "steps": ["Boil the pasta.", "Add the sauce."],
        "notes": "Read by the fake AI.",
        "source": "",
        "image": "",
        "image_issue": "",
        "ai": True,
    }
    [task] = ai.calls
    assert "<source>\nBoil 200 g pasta. Add the sauce.\n</source>" in task.instructions
    assert task.attachments == []
    assert [str(key) for key in task.structure.schema] == [
        "title",
        "ingredients",
        "steps",
        "time",
        "servings",
        "notes",
        "language",
    ]
    # Nothing is saved and nobody is told about a change.
    assert before["recipes"] == []
    assert client.events == []
    assert async_get_store(hass).library.snapshot()["recipes"] == []


async def test_the_draft_can_be_saved_like_any_recipe(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Preferred AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)
    draft = (await call(client, "import/text", text="Pasta"))["result"]

    fields = {k: v for k, v in draft.items() if k not in ("image_issue", "ai")}
    saved = await call(client, "recipe/save", tags=[], **fields)

    assert saved["success"], saved
    assert saved["result"]["title"] == "Tomato pasta"


# -- a picture


async def test_a_picture_is_handed_to_the_ai_as_an_attachment(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Vision AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)
    name = await upload(client, JPEG)

    response = await call(client, "import/text", image=name)

    assert response["success"], response
    [task] = ai.calls
    # The AI got the real file, with its real type.
    assert task.attachments == [("image/jpeg", JPEG)]
    assert "attached picture" in task.instructions
    assert "<source>" not in task.instructions


async def test_a_note_goes_along_with_the_picture(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Vision AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)

    await call(client, "import/text", image=name, text="page 12")

    [task] = ai.calls
    assert "<source>\npage 12\n</source>" in task.instructions
    assert len(task.attachments) == 1


async def test_the_picture_does_not_become_the_photo_and_is_left_to_the_caller(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Vision AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)

    draft = (await call(client, "import/text", image=name))["result"]

    assert draft["image"] == ""
    assert image_files(image_dir) == [name]  # the card discards it afterwards
    assert (await call(client, "image/discard", image=name))["success"]
    assert image_files(image_dir) == []


# -- which entity does the job


async def test_each_job_uses_its_own_entity_and_the_choice_is_read_each_time(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    text_ai = FakeAI("Text AI", answer={**RECIPE, "title": "From text"})
    image_ai = FakeAI("Image AI", answer={**RECIPE, "title": "From picture"})
    default = FakeAI("Default AI", answer={**RECIPE, "title": "From default"})
    await setup_ai(hass, text_ai, image_ai, default, preferred=default)
    entry = await setup_entry(
        hass, {CONF_AI_TEXT: text_ai.entity_id, CONF_AI_IMAGE: image_ai.entity_id}
    )
    client = await hass_ws_client(hass)
    name = await upload(client)

    text = await call(client, "import/text", text="Pasta")
    picture_ = await call(client, "import/text", image=name)

    assert text["result"]["title"] == "From text"
    assert picture_["result"]["title"] == "From picture"
    assert (len(text_ai.calls), len(image_ai.calls), len(default.calls)) == (1, 1, 0)

    # The choice is changed in the settings: no restart or reload is needed.
    hass.config_entries.async_update_entry(entry, options={CONF_AI_IMAGE: ""})
    await hass.async_block_till_done()
    again = await call(client, "import/text", text="Pasta")
    assert again["result"]["title"] == "From default"
    assert len(text_ai.calls) == 1


# -- when it cannot work


async def test_without_ai_task_there_is_no_ai(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="Pasta")

    assert error_code(response) == "ai_unavailable"


async def test_without_any_chosen_or_preferred_entity_there_is_no_ai(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Unused AI")
    await setup_ai(hass, ai)  # no preferred entity
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="Pasta")

    assert error_code(response) == "ai_unavailable"
    assert ai.calls == []


async def test_a_chosen_entity_that_does_not_exist_any_more_is_unavailable(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Real AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_AI_TEXT: "ai_task.removed"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="Pasta")

    assert error_code(response) == "ai_unavailable"
    assert ai.calls == []  # no silent switch to another provider


async def test_an_entity_without_attachments_cannot_read_a_picture(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Text only AI", attachments=False)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)

    picture_ = await call(client, "import/text", image=name)
    text = await call(client, "import/text", text="Pasta")

    assert error_code(picture_) == "ai_no_attachments"
    assert text["success"]  # it can still read text


async def test_a_failing_provider_is_reported_without_its_message(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, caplog
) -> None:
    ai = FakeAI("Broken AI", answer=HomeAssistantError("quota exceeded for key sk-1"))
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="Pasta")

    assert error_code(response) == "ai_failed"
    assert "sk-1" not in json.dumps(response)  # nothing of it reaches the card
    assert "quota exceeded" in caplog.text  # but the log says what happened


async def test_an_ai_that_takes_too_long_is_stopped(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, monkeypatch
) -> None:
    monkeypatch.setattr(ai_import, "AI_TIMEOUT", 0.05)
    ai = FakeAI("Slow AI", wait=never)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="Pasta")

    assert error_code(response) == "ai_timeout"


@pytest.mark.parametrize("answer", ["a recipe", ["a"], 5])
async def test_an_answer_that_is_not_structured_failed(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, answer
) -> None:
    ai = FakeAI("Odd AI", answer=answer)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    assert error_code(await call(client, "import/text", text="x")) == "ai_failed"


@pytest.mark.parametrize(
    "answer",
    [{}, {"title": "", "ingredients": [], "steps": []}, {"title": "Soup"}],
)
async def test_an_answer_without_a_recipe_is_no_recipe(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, answer
) -> None:
    ai = FakeAI("Honest AI", answer=answer)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    assert error_code(await call(client, "import/text", text="Hi")) == "no_recipe"


@pytest.mark.parametrize(
    ("data", "code"),
    [
        ({}, "invalid_format"),
        ({"text": "   "}, "invalid_format"),
        ({"text": "x" * (MAX_TEXT + 1)}, "invalid_format"),
        ({"image": "../../secret.jpg"}, "invalid_format"),
        ({"image": "nope.jpg"}, "invalid_format"),
        ({"image": "0" * 32 + ".jpg"}, "not_found"),  # valid name, no such file
    ],
)
async def test_bad_requests_never_reach_the_ai(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, data: dict, code: str
) -> None:
    ai = FakeAI("Preferred AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    assert error_code(await call(client, "import/text", **data)) == code
    assert ai.calls == []


async def test_the_longest_text_is_still_accepted(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Preferred AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/text", text="x" * MAX_TEXT)

    assert response["success"], response


async def test_only_two_ai_imports_run_at_the_same_time(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    gate = asyncio.Event()
    ai = FakeAI("Slow AI", wait=gate.wait)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    for _ in range(3):
        await client.send_json_auto_id(
            {"type": f"{DOMAIN}/import/text", "text": "Pasta"}
        )
    for _ in range(100):
        if len(ai.calls) >= 2:
            break
        await asyncio.sleep(0.02)
    await asyncio.sleep(0.2)
    assert len(ai.calls) == 2  # the third one waits for a free place

    gate.set()
    results = [await client.receive_json() for _ in range(3)]
    assert all(result["success"] for result in results)
    assert len(ai.calls) == 3


# -- the media source


async def test_the_media_source_resolves_stored_pictures(
    hass: HomeAssistant, image_dir: Path
) -> None:
    assert await async_setup_component(hass, "media_source", {})
    await setup_entry(hass)
    name = await hass.async_add_executor_job(
        async_get_store(hass).images.save, JPEG, "jpg"
    )

    media = await media_source.async_resolve_media(
        hass, f"media-source://{DOMAIN}/{name}", None
    )

    assert media.mime_type == "image/jpeg"
    assert media.path == image_dir / name
    assert media.path.read_bytes() == JPEG


@pytest.mark.parametrize(
    "identifier",
    ["../x.jpg", "..%2Fx.jpg", "nope.jpg", "0" * 32 + ".jpg", "0" * 32 + ".gif", ""],
)
async def test_the_media_source_resolves_nothing_else(
    hass: HomeAssistant, image_dir: Path, identifier: str
) -> None:
    assert await async_setup_component(hass, "media_source", {})
    await setup_entry(hass)
    image_dir.mkdir(parents=True)
    (image_dir.parent / "x.jpg").write_bytes(JPEG)  # next to, not in, the folder

    with pytest.raises(Unresolvable):
        await media_source.async_resolve_media(
            hass, f"media-source://{DOMAIN}/{identifier}", None
        )


async def test_the_media_source_is_empty_when_browsed(
    hass: HomeAssistant, image_dir: Path
) -> None:
    assert await async_setup_component(hass, "media_source", {})
    await setup_entry(hass)
    await hass.async_add_executor_job(async_get_store(hass).images.save, JPEG, "jpg")

    folder = await media_source.async_browse_media(hass, f"media-source://{DOMAIN}")

    assert folder.children == []


async def test_the_media_source_resolves_nothing_when_unloaded(
    hass: HomeAssistant, image_dir: Path
) -> None:
    assert await async_setup_component(hass, "media_source", {})
    entry = await setup_entry(hass)
    name = await hass.async_add_executor_job(
        async_get_store(hass).images.save, JPEG, "jpg"
    )
    assert await hass.config_entries.async_unload(entry.entry_id)

    with pytest.raises(Unresolvable):
        await media_source.async_resolve_media(
            hass, f"media-source://{DOMAIN}/{name}", None
        )


# -- web pages without structured data


async def test_a_page_without_structured_data_is_read_by_the_ai(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    site = await make_site(
        {
            "/page": plain_page(
                f"<nav>Menu</nav>{BODY}<script>var secret = 'leak';</script>",
                head='<meta property="og:image" content="/img/p.jpg">',
            ),
            "/img/p.jpg": picture(PAGE_JPEG),
        }
    )
    ai = FakeAI("Page AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/page"))

    assert response["success"], response
    draft = response["result"]
    assert draft["ai"] is True
    assert draft["title"] == "Tomato pasta"
    assert draft["source"] == site.url("/page")
    assert draft["image_issue"] == ""
    assert (image_dir / draft["image"]).read_bytes() == PAGE_JPEG
    [task] = ai.calls
    assert "Dish\nTomato pasta\n200 g pasta" in task.instructions
    assert "Menu" not in task.instructions  # only the content of the page
    assert "leak" not in task.instructions
    assert task.attachments == []


async def test_a_page_with_structured_data_does_not_use_the_ai(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    site = await make_site({"/r": recipe_page(None)})
    ai = FakeAI("Page AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/r"))

    assert response["success"], response
    assert response["result"]["ai"] is False
    assert ai.calls == []  # nothing is sent to a provider


async def test_the_page_picture_problem_is_reported_for_ai_drafts_too(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    site = await make_site({"/page": plain_page()})
    ai = FakeAI("Page AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/page"))

    assert response["result"]["image"] == ""
    assert response["result"]["image_issue"] == "not_found"


@pytest.mark.parametrize("with_ai_task", [False, True])
async def test_without_a_usable_ai_a_page_has_no_recipe(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path, with_ai_task
) -> None:
    site = await make_site({"/page": plain_page()})
    ai = FakeAI("Unused AI")
    if with_ai_task:
        await setup_ai(hass, ai)  # but no preferred entity
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/page"))

    assert error_code(response) == "no_recipe"
    assert ai.calls == []


@pytest.mark.parametrize(
    "body", ["<div id='app'></div><script>x</script>", "<p>Pasta</p>", ""]
)
async def test_a_page_with_hardly_any_text_is_not_sent_to_the_ai(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path, body: str
) -> None:
    # For example an app that only shows its content after scripts have run.
    site = await make_site({"/app": plain_page(body)})
    ai = FakeAI("Page AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/app"))

    assert error_code(response) == "no_recipe"
    assert ai.calls == []


async def test_what_is_sent_for_a_page_is_limited(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    body = "".join(f"<p>line {i:06d} of the page</p>" for i in range(20000))
    site = await make_site({"/big": plain_page(body)})
    ai = FakeAI("Page AI")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/big"))

    assert response["success"], response
    assert len(ai.calls[0].instructions) < MAX_TEXT + 2000


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (HomeAssistantError("boom"), "ai_failed"),
        ({}, "no_recipe"),
        ("text", "ai_failed"),
    ],
)
async def test_what_goes_wrong_with_the_ai_is_reported_for_a_page(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path, answer, code
) -> None:
    site = await make_site({"/page": plain_page()})
    ai = FakeAI("Page AI", answer=answer)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/page"))

    assert error_code(response) == code
    assert image_files(image_dir) == []  # no picture is kept for a failed import
