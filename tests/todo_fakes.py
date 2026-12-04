"""A fake to-do list for tests, running on the real to-do integration."""

import asyncio

from homeassistant.components.todo import (
    TodoItem,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    MockModule,
    MockPlatform,
    mock_config_flow,
    mock_integration,
    mock_platform,
)


class FakeFlow(ConfigFlow):
    """Lets Home Assistant create entries of the fake provider."""


class FakeTodoList(TodoListEntity):
    """A to-do list that keeps the items it is given.

    ``refuse`` holds items that it does not take (it raises an error for
    them), ``hang`` holds items that it never answers for.
    """

    _attr_has_entity_name = False

    def __init__(
        self,
        name: str,
        *,
        can_create: bool = True,
        refuse: set[str] | None = None,
        hang: set[str] | None = None,
    ) -> None:
        self._attr_name = name
        self._attr_unique_id = name
        self._attr_supported_features = (
            TodoListEntityFeature.CREATE_TODO_ITEM if can_create else 0
        )
        self._attr_todo_items = []
        self.refuse = refuse or set()
        self.hang = hang or set()

    @property
    def summaries(self) -> list[str]:
        """The items on the list, in the order they were added."""
        return [item.summary for item in self._attr_todo_items]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        if item.summary in self.hang:
            await asyncio.Event().wait()
        if item.summary in self.refuse:
            raise HomeAssistantError("the list refuses this item")
        self._attr_todo_items.append(item)
        self.async_write_ha_state()


async def setup_todo(hass: HomeAssistant, *lists: FakeTodoList) -> list[FakeTodoList]:
    """Set up the to-do integration with the given fake lists."""
    assert await async_setup_component(hass, "todo", {})

    async def setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.TODO])
        return True

    async def setup_platform(hass: HomeAssistant, entry: ConfigEntry, add) -> None:
        add(list(lists))

    mock_integration(hass, MockModule("fake_todo", async_setup_entry=setup_entry))
    mock_platform(hass, "fake_todo.config_flow", None)
    mock_platform(
        hass, "fake_todo.todo", MockPlatform(async_setup_entry=setup_platform)
    )
    entry = MockConfigEntry(domain="fake_todo")
    entry.add_to_hass(hass)
    with mock_config_flow("fake_todo", FakeFlow):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return list(lists)
