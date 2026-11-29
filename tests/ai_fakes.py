"""A fake AI Task provider for tests, running on the real AI Task integration."""

import asyncio
import json
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from homeassistant.components import conversation
from homeassistant.components.ai_task import (
    AITaskEntity,
    AITaskEntityFeature,
    GenDataTask,
    GenDataTaskResult,
)
from homeassistant.components.ai_task.const import DATA_PREFERENCES
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigSubentryData,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    MockPlatform,
    mock_config_flow,
    mock_integration,
    mock_platform,
)

RECIPE: dict[str, Any] = {
    "title": "Tomato pasta",
    "ingredients": ["200 g pasta", "1 can tomatoes"],
    "steps": ["Boil the pasta.", "Add the sauce."],
    "time": "30 min",
    "servings": "4",
    "notes": "Read by the fake AI.",
}


class FakeFlow(ConfigFlow):
    """Lets Home Assistant create entries of the fake provider."""


class Call:
    """What one task handed to the fake AI."""

    def __init__(self, task: GenDataTask) -> None:
        self.instructions = task.instructions
        self.structure = task.structure
        self.name = task.name
        # The files are only there while the task runs, so they are read now.
        self.attachments = [
            (a.mime_type, Path(a.path).read_bytes()) for a in task.attachments or []
        ]


class FakeAI(AITaskEntity):
    """An AI Task entity that answers with a fixed result and records its tasks."""

    _attr_has_entity_name = False

    def __init__(
        self,
        name: str,
        *,
        answer: Any = None,
        attachments: bool = True,
        wait: Callable[[], Any] | None = None,
    ) -> None:
        self._attr_name = name
        self._attr_unique_id = name
        self._attr_supported_features = AITaskEntityFeature.GENERATE_DATA | (
            AITaskEntityFeature.SUPPORT_ATTACHMENTS if attachments else 0
        )
        self.answer: Any = RECIPE if answer is None else answer
        self.calls: list[Call] = []
        self.wait = wait

    async def _async_generate_data(
        self, task: GenDataTask, chat_log: conversation.ChatLog
    ) -> GenDataTaskResult:
        self.calls.append(Call(task))
        if self.wait is not None:
            await self.wait()
        if isinstance(self.answer, Exception):
            raise self.answer
        return GenDataTaskResult(
            conversation_id=chat_log.conversation_id, data=self.answer
        )


async def setup_ai(
    hass: HomeAssistant, *entities: FakeAI, preferred: FakeAI | None = None
) -> list[FakeAI]:
    """Set up AI Task with the given fake entities."""
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "ai_task", {})

    async def setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.AI_TASK])
        return True

    async def setup_platform(hass: HomeAssistant, entry: ConfigEntry, add) -> None:
        add(list(entities))

    mock_integration(hass, MockModule("fake_ai", async_setup_entry=setup_entry))
    mock_platform(hass, "fake_ai.config_flow", None)
    mock_platform(
        hass, "fake_ai.ai_task", MockPlatform(async_setup_entry=setup_platform)
    )
    entry = MockConfigEntry(domain="fake_ai")
    entry.add_to_hass(hass)
    with mock_config_flow("fake_ai", FakeFlow):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    if preferred is not None:
        hass.data[DATA_PREFERENCES].async_set_preferences(
            gen_data_entity_id=preferred.entity_id
        )
    return list(entities)


async def never() -> None:
    """Wait for ever (for tests of the time limit)."""
    await asyncio.Event().wait()


GEMINI_ANSWER = {
    "title": "Tomato pasta",
    "ingredients": ["200 g pasta", "1 can tomatoes"],
    "steps": ["Boil the pasta.", "Add the sauce."],
    "time": "30 min",
    "servings": "4",
    "notes": "Watched by the fake Gemini.",
}


class FakeGemini:
    """The client of the Google integration (its ``aio.models`` part only).

    ``answer`` is the text Gemini answers with, an exception to raise, or a
    function that makes the answer.
    """

    def __init__(self, answer: Any = None, wait: Callable[[], Any] | None = None):
        self.answer = json.dumps(GEMINI_ANSWER) if answer is None else answer
        self.wait = wait
        self.calls: list[dict[str, Any]] = []
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._run))

    async def _run(self, *, model: str, contents: Any, config: Any) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        if self.wait is not None:
            await self.wait()
        if isinstance(self.answer, Exception):
            raise self.answer
        return SimpleNamespace(text=self.answer)


async def setup_gemini(
    hass: HomeAssistant,
    client: Any,
    *,
    model: str | None = "models/gemini-test",
    domain: str = "google_generative_ai_conversation",
    state: ConfigEntryState = ConfigEntryState.LOADED,
) -> str:
    """Add a Gemini AI Task entity (a config entry, its subentry, an entity).

    Returns the entity id. Only what the integration looks at is there: the
    entity registry entry, the config entry with its client and the subentry
    with the chosen model.
    """
    data = {} if model is None else {"chat_model": model}
    # The real Google integration needs a library that tests do not install.
    mock_integration(hass, MockModule(domain))
    entry = MockConfigEntry(
        domain=domain,
        subentries_data=[
            ConfigSubentryData(
                data=data,
                subentry_type="ai_task_data",
                title="Google AI Task",
                unique_id=None,
                subentry_id="sub1",
            )
        ],
    )
    entry.add_to_hass(hass)
    entry.runtime_data = client
    entry.mock_state(hass, state)
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        "ai_task",
        domain,
        "gemini-1",
        config_entry=entry,
        config_subentry_id="sub1",
        suggested_object_id="google_ai_task",
    )
    return entity.entity_id
