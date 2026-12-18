"""HTTP view that serves the recipe photos, to signed-in users only."""

from __future__ import annotations

from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView

from .const import DOMAIN, IMAGE_URL_BASE
from .images import CONTENT_TYPES
from .storage import async_get_store

# The view needs a login like the rest of the Home Assistant API. A browser
# cannot send the login with an <img> tag, so the card asks for a signed
# address (``recipe_library/image/sign``) that is valid for an hour and only
# for that one photo. The photos are private: they are not stored by the
# browser, and no cache in between may keep them.
_HEADERS = {
    "Cache-Control": "private, no-store",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; sandbox",
}


class RecipeImageView(HomeAssistantView):
    """Serve one stored photo."""

    url = f"{IMAGE_URL_BASE}/{{filename}}"
    name = f"api:{DOMAIN}:image"

    async def get(self, request: web.Request, filename: str) -> web.FileResponse:
        """Return the photo, or 404 for any unknown or invalid name."""
        hass = request.app[KEY_HASS]
        store = async_get_store(hass)
        path = store.images.path(filename) if store is not None else None
        if path is None or not await hass.async_add_executor_job(path.is_file):
            raise web.HTTPNotFound
        content_type = CONTENT_TYPES[path.suffix.lstrip(".")]
        return web.FileResponse(
            path, headers={**_HEADERS, "Content-Type": content_type}
        )
