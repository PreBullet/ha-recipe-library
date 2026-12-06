"""Tests for the preferred language and the translation of imported recipes."""

import asyncio
import json
from pathlib import Path

import pytest
from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import llm
from voluptuous_openapi import convert

from custom_components.recipe_library import ai_import
from custom_components.recipe_library.const import (
    CONF_AI_TEXT,
    CONF_LANGUAGE,
    DOMAIN,
    MAX_PARALLEL_IMPORTS,
)
from custom_components.recipe_library.storage import async_get_store
from custom_components.recipe_library.translation import (
    preferred_language,
    with_offer,
)

from .ai_fakes import RECIPE, FakeAI, never, setup_ai
from .test_ai_settings import setup_entry
from .test_integration import call, subscribe
from .test_web_import import recipe_json

GERMAN = {
    "title": "Tomatenpasta",
    "time": "30 Min.",
    "servings": "4",
    "ingredients": ["200 g Nudeln", "1 Dose Tomaten"],
    "steps": ["Die Nudeln kochen.", "Die Sauce zugeben."],
    "notes": "Vom Test-KI übersetzt.",
}
ENGLISH_DRAFT = {
    "title": "Tomato pasta",
    "time": "30 min",
    "servings": "4",
    "ingredients": ["200 g pasta", "1 can tomatoes"],
    "steps": ["Boil the pasta.", "Add the sauce."],
    "notes": "Quick and simple.",
}


def error_code(response: dict) -> str:
    assert not response["success"], response
    return response["error"]["code"]


def page_in(lang: str | None, in_language: str | None = None):
    """A page with a recipe whose ``<html>`` names ``lang``."""

    async def handler(request: web.Request) -> web.Response:
        data = recipe_json(None)
        if in_language is not None:
            data["inLanguage"] = in_language
        tag = f'<html lang="{lang}">' if lang else "<html>"
        body = (
            f"{tag}<head><script type='application/ld+json'>{json.dumps(data)}"
            "</script></head><body>Hi</body></html>"
        )
        return web.Response(text=body, content_type="text/html")

    return handler


# -- the preferred language


async def test_without_a_choice_the_language_of_home_assistant_is_preferred(
    hass: HomeAssistant,
) -> None:
    await setup_entry(hass)

    assert preferred_language(hass) == "en"
    hass.config.language = "de"
    assert preferred_language(hass) == "de"
    hass.config.language = "pt-BR"
    assert preferred_language(hass) == "pt"


async def test_a_chosen_language_wins_over_the_one_of_home_assistant(
    hass: HomeAssistant,
) -> None:
    hass.config.language = "en"
    await setup_entry(hass, {CONF_LANGUAGE: "de"})

    assert preferred_language(hass) == "de"


@pytest.mark.parametrize("chosen", ["", None, "nonsense!", 5])
async def test_a_choice_that_is_no_language_means_the_default(
    hass: HomeAssistant, chosen: object
) -> None:
    hass.config.language = "fr"
    await setup_entry(hass, {CONF_LANGUAGE: chosen})

    assert preferred_language(hass) == "fr"


async def test_without_a_config_entry_the_language_of_home_assistant_is_used(
    hass: HomeAssistant,
) -> None:
    hass.config.language = "nl"
    assert preferred_language(hass) == "nl"
    hass.config.language = ""
    assert preferred_language(hass) == "en"


async def test_the_choice_is_read_when_it_is_used(hass: HomeAssistant) -> None:
    entry = await setup_entry(hass, {CONF_LANGUAGE: "de"})

    hass.config_entries.async_update_entry(entry, options={CONF_LANGUAGE: "it"})

    assert preferred_language(hass) == "it"


async def test_pages_are_asked_for_in_the_preferred_language(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    await setup_entry(hass, {CONF_LANGUAGE: "fr"})
    site = await make_site({"/recipe": page_in("fr")})
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/recipe"))

    assert response["success"], response
    assert site.requests[0].headers["Accept-Language"].startswith("fr")


# -- when a translation is offered


async def test_a_page_in_another_language_gets_an_offer(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    ai = FakeAI("Translator")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    site = await make_site({"/recipe": page_in("en")})
    client = await hass_ws_client(hass)

    response = await call(client, "import/url", url=site.url("/recipe"))

    assert response["success"], response
    draft = response["result"]
    assert draft["language"] == "en"
    assert draft["translate"] == {"from": "en", "to": "de"}
    assert draft["ai"] is False
    assert ai.calls == []  # nothing is translated before the user agrees


async def test_the_offer_goes_by_the_language_of_the_recipe_data_first(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    ai = FakeAI("Translator")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    site = await make_site({"/recipe": page_in("de", in_language="en-US")})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert draft["translate"] == {"from": "en", "to": "de"}


@pytest.mark.parametrize("page_language", ["de", "de-AT", "DE"])
async def test_a_page_in_the_preferred_language_gets_no_offer(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path, page_language: str
) -> None:
    ai = FakeAI("Translator")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    site = await make_site({"/recipe": page_in(page_language)})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert draft["language"] == "de"
    assert "translate" not in draft


async def test_a_page_whose_language_is_not_known_gets_no_offer(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    ai = FakeAI("Translator")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    site = await make_site({"/recipe": page_in(None)})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert "language" not in draft and "translate" not in draft


async def test_without_an_ai_there_is_no_offer(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    await setup_entry(hass, {CONF_LANGUAGE: "de"})  # AI Task is not set up
    site = await make_site({"/recipe": page_in("en")})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert draft["language"] == "en"  # the language is still reported
    assert "translate" not in draft


async def test_an_ai_task_without_a_usable_entity_is_no_ai(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    await setup_ai(hass, FakeAI("Unused"))  # set up, but nothing is preferred
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    site = await make_site({"/recipe": page_in("en")})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert "translate" not in draft


async def test_a_chosen_entity_counts_as_an_ai(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    ai = FakeAI("Chosen")
    await setup_ai(hass, ai)  # not preferred, but chosen in the options
    await setup_entry(hass, {CONF_LANGUAGE: "de", CONF_AI_TEXT: ai.entity_id})
    site = await make_site({"/recipe": page_in("en")})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert draft["translate"] == {"from": "en", "to": "de"}


async def test_the_language_of_home_assistant_is_the_default_target(
    hass: HomeAssistant, hass_ws_client, make_site, image_dir: Path
) -> None:
    hass.config.language = "de"
    ai = FakeAI("Translator")
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)  # no language chosen
    site = await make_site({"/recipe": page_in("en")})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/url", url=site.url("/recipe")))["result"]

    assert draft["translate"] == {"from": "en", "to": "de"}


async def test_a_text_read_by_the_ai_in_another_language_gets_an_offer(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Reader", answer={**RECIPE, "language": "en"})
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/text", text="Boil 200 g pasta."))["result"]

    assert draft["language"] == "en"
    assert draft["translate"] == {"from": "en", "to": "de"}
    assert len(ai.calls) == 1  # only the reading, not a translation


async def test_a_text_read_in_the_preferred_language_gets_no_offer(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Reader", answer={**RECIPE, "language": "de"})
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/text", text="Nudeln kochen."))["result"]

    assert "translate" not in draft


async def test_a_text_without_a_named_language_gets_no_offer(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Reader")  # the answer names no language
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    draft = (await call(client, "import/text", text="Boil it."))["result"]

    assert "language" not in draft and "translate" not in draft


async def test_the_offer_is_the_only_change_to_a_draft(hass: HomeAssistant) -> None:
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    draft = {"title": "x", "language": "en", "ai": True}

    assert with_offer(hass, draft) is draft
    assert draft == {
        "title": "x",
        "language": "en",
        "ai": True,
        "translate": {"from": "en", "to": "de"},
    }


# -- the translation itself


async def test_a_recipe_is_translated_into_the_preferred_language(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Translator", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)
    before = await subscribe(client)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert response["success"], response
    assert response["result"] == {**GERMAN, "language": "de"}
    [task] = ai.calls
    assert "into German (language code 'de')" in task.instructions
    for text in ("Tomato pasta", "200 g pasta", "Boil the pasta.", "Quick and simple."):
        assert text in task.instructions
    assert task.attachments == []
    assert [str(key) for key in task.structure.schema] == [
        "title",
        "ingredients",
        "steps",
        "time",
        "servings",
        "notes",
    ]
    # Nothing is saved and nobody is told about a change.
    assert before["recipes"] == []
    assert client.events == []
    assert async_get_store(hass).library.snapshot()["recipes"] == []


async def test_the_translation_is_understood_by_the_providers(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    schema = convert(
        ai_import._structure(ai_import.TRANSLATED_FIELDS),
        custom_serializer=llm.selector_serializer,
    )

    assert schema["required"] == ["title", "ingredients", "steps"]
    assert set(schema["properties"]) == {
        "title",
        "ingredients",
        "steps",
        "time",
        "servings",
        "notes",
    }
    assert all(p["description"] for p in schema["properties"].values())


async def test_the_translation_uses_the_entity_for_texts(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    preferred = FakeAI("Preferred", answer={"title": "wrong"})
    chosen = FakeAI("Chosen", answer=GERMAN)
    await setup_ai(hass, preferred, chosen, preferred=preferred)
    await setup_entry(hass, {CONF_LANGUAGE: "de", CONF_AI_TEXT: chosen.entity_id})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert response["success"], response
    assert len(chosen.calls) == 1 and preferred.calls == []


async def test_the_translation_goes_to_the_language_of_home_assistant_by_default(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    hass.config.language = "fr"
    ai = FakeAI("Translator", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert response["result"]["language"] == "fr"
    assert "French (language code 'fr')" in ai.calls[0].instructions


async def test_the_target_cannot_be_chosen_by_the_caller(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Translator", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", language="ru", **ENGLISH_DRAFT)

    assert not response["success"]  # not part of the command


async def test_only_a_title_is_needed_and_missing_parts_stay_empty(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI(
        "Translator",
        answer={"title": "Nudeln", "ingredients": [], "steps": ["Kochen."]},
    )
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", title="Pasta", steps=["Cook."])

    assert response["success"], response
    assert response["result"] == {
        "title": "Nudeln",
        "time": "",
        "servings": "",
        "ingredients": [],
        "steps": ["Kochen."],
        "notes": "",
        "language": "de",
    }


async def test_a_recipe_without_a_title_is_not_translated(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Translator", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", title="   ", steps=["Cook."])

    assert error_code(response) == "invalid_format"
    assert ai.calls == []


async def test_what_is_sent_to_the_ai_is_limited(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Translator", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    await call(
        client,
        "import/translate",
        title="Pasta",
        ingredients=[f"zutat-{n}" for n in range(500)],
        notes="n" * 20000,
    )

    [task] = ai.calls
    assert "zutat-199" in task.instructions
    assert "zutat-200" not in task.instructions
    assert len(task.instructions) < 40000


async def test_a_translation_that_loses_a_step_is_refused(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Translator", answer={**GERMAN, "steps": ["Alles zusammen."]})
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert error_code(response) == "ai_failed"


async def test_without_ai_task_the_translation_is_unavailable(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert error_code(response) == "ai_unavailable"


async def test_a_chosen_entity_that_is_gone_does_not_fall_back_to_another(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Real", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de", CONF_AI_TEXT: "ai_task.removed"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert error_code(response) == "ai_unavailable"
    assert ai.calls == []


async def test_a_failing_provider_is_reported_without_its_message(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Broken", answer=HomeAssistantError("quota exceeded for key sk-1"))
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert error_code(response) == "ai_failed"
    assert "sk-1" not in json.dumps(response)


async def test_a_translation_that_takes_too_long_is_stopped(
    hass: HomeAssistant,
    hass_ws_client,
    image_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ai_import, "AI_TIMEOUT", 0.05)
    ai = FakeAI("Slow", wait=never)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    client = await hass_ws_client(hass)

    response = await call(client, "import/translate", **ENGLISH_DRAFT)

    assert error_code(response) == "ai_timeout"


async def test_translations_share_the_slots_of_the_imports(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    ai = FakeAI("Translator", answer=GERMAN)
    await setup_ai(hass, ai, preferred=ai)
    await setup_entry(hass, {CONF_LANGUAGE: "de"})
    store = async_get_store(hass)
    client = await hass_ws_client(hass)
    for _ in range(MAX_PARALLEL_IMPORTS):
        await store.import_slots.acquire()

    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/import/translate", **ENGLISH_DRAFT}
    )
    await asyncio.sleep(0.2)  # time enough for the command to reach the AI if it could
    assert ai.calls == []  # waiting for a free slot

    store.import_slots.release()
    response = await client.receive_json()

    assert response["success"], response
    assert len(ai.calls) == 1
