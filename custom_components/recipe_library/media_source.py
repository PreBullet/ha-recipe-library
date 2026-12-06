"""Hand uploaded pictures to AI Task as attachments.

AI Task only accepts attachments that come from a media source. This one makes
the stored pictures of the library available under
``media-source://recipe_library/<file name>``, so a screenshot that was just
uploaded can be read by the AI without writing anything into the media folder.
It is not meant for browsing: the entry in the media browser stays empty.
"""

from __future__ import annotations

from homeassistant.components.media_player import MediaClass
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .const import DOMAIN, IMAGE_URL_BASE
from .images import CONTENT_TYPES
from .storage import async_get_store


async def async_get_media_source(hass: HomeAssistant) -> MediaSource:
    """Set up the media source of the library."""
    return RecipeMediaSource(hass)


class RecipeMediaSource(MediaSource):
    """The stored pictures, resolvable but not browsable."""

    name = "Recipe Library"

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember Home Assistant."""
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """Return the file of a stored picture."""
        store = async_get_store(self.hass)
        name = item.identifier
        path = store.images.path(name) if store is not None else None
        if path is None or not await self.hass.async_add_executor_job(path.is_file):
            raise Unresolvable("this picture does not exist")
        mime = CONTENT_TYPES[name.rsplit(".", 1)[1]]
        return PlayMedia(f"{IMAGE_URL_BASE}/{name}", mime, path=path)

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Show an empty folder: the pictures are not listed."""
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=None,
            media_class=MediaClass.DIRECTORY,
            media_content_type="",
            title=self.name,
            can_play=False,
            can_expand=True,
            children=[],
        )
