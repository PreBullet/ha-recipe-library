"""A fake AI Task provider for tests, running on the real AI Task integration."""

import asyncio
from collections.abc import Callable
from pathlib import Path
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
    ConfigFlow,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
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
