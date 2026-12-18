"""WebSocket API used by the dashboard card.

All commands are available to every authenticated Home Assistant user, there
is no separate user management. A custom ``subscribe`` command is used instead
of the generic event subscription because the latter is admin-only.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import Context, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .ai_import import async_import_text, async_translate
from .ai_recipe import clean_for_translation
from .const import (
    DOMAIN,
    IMAGE_SIGN_VALID,
    IMAGE_URL_BASE,
    MAX_SIGN_IMAGES,
    SIGNAL_CHANGED,
)
from .images import decode_upload
from .library import (
    IMAGE_NAME_RE,
    InvalidDataError,
    LibraryError,
    NotFoundError,
    check_image_name,
)
from .shopping import async_add_items, clean_items, configured_list, settings
from .storage import RecipeStore, async_get_store
from .translation import preferred_language, with_offer
from .web_import import async_import_url

_LOGGER = logging.getLogger(__name__)


def _store_or_error(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> RecipeStore | None:
    """Return the store, or answer with an error if the integration is unloaded."""
    store = async_get_store(hass)
    if store is None:
        connection.send_error(msg["id"], "not_loaded", "Recipe Library is not set up")
    return store


def _run(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    action: Callable[[RecipeStore], Any],
) -> None:
    """Run a change on the library, persist it and answer the request."""
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    try:
        result = action(store)
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    # Subscribers (including the sender's own card) get the new snapshot before
    # the answer, so when the card's request returns its data is already current.
    store.async_changed()
    connection.send_result(msg["id"], result)


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register all WebSocket commands."""
    for command in (
        ws_subscribe,
        ws_recipe_save,
        ws_recipe_delete,
        ws_tag_create,
        ws_tag_rename,
        ws_tag_delete,
        ws_image_upload,
        ws_image_discard,
        ws_image_sign,
        ws_import_url,
        ws_import_text,
        ws_import_translate,
        ws_todo_add,
    ):
        websocket_api.async_register_command(hass, command)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send all tags and recipes and the settings now and after every change.

    The event is the library snapshot, ``{"tags", "recipes"}``, plus
    ``settings``: ``{"todo_list": <entity id of the shopping list or None>}``.
    """
    if _store_or_error(hass, connection, msg) is None:
        return

    @callback
    def _send_snapshot() -> None:
        current = async_get_store(hass)
        if current is not None:
            snapshot = {**current.library.snapshot(), "settings": settings(hass)}
            connection.send_message(websocket_api.event_message(msg["id"], snapshot))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_CHANGED, _send_snapshot
    )
    connection.send_result(msg["id"])
    _send_snapshot()


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/recipe/save",
        # Omit recipe_id to create a new recipe.
        vol.Optional("recipe_id"): cv.string,
        vol.Required("title"): cv.string,
        vol.Optional("time"): cv.string,
        vol.Optional("servings"): cv.string,
        vol.Optional("tags"): [cv.string],
        vol.Optional("ingredients"): [cv.string],
        vol.Optional("steps"): [cv.string],
        vol.Optional("notes"): cv.string,
        vol.Optional("source"): cv.string,
        # File name returned by image/upload, or empty for no photo.
        vol.Optional("image"): cv.string,
    }
)
@websocket_api.async_response
async def ws_recipe_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Create a recipe or replace the editable fields of an existing one."""
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    fields = {k: v for k, v in msg.items() if k not in ("id", "type", "recipe_id")}
    recipe_id = msg.get("recipe_id")
    try:
        previous = store.library.get_recipe(recipe_id)["image"] if recipe_id else ""
        image = check_image_name(fields.get("image"))
        if (
            image
            and image != previous
            and not await hass.async_add_executor_job(store.images.exists, image)
        ):
            raise NotFoundError("image not found")
        result = store.library.save_recipe(fields, recipe_id)
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    store.async_changed()
    connection.send_result(msg["id"], result)
    if previous and previous != result["image"]:
        await store.async_release_image(previous)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/recipe/delete",
        vol.Required("recipe_id"): cv.string,
    }
)
@websocket_api.async_response
async def ws_recipe_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete a recipe and its photo."""
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    try:
        image = store.library.get_recipe(msg["recipe_id"])["image"]
        store.library.delete_recipe(msg["recipe_id"])
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    store.async_changed()
    connection.send_result(msg["id"])
    await store.async_release_image(image)


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/tag/create", vol.Required("name"): cv.string}
)
@callback
def ws_tag_create(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Create a tag (returns the existing one if the name is already taken)."""
    _run(hass, connection, msg, lambda store: store.library.create_tag(msg["name"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/tag/rename",
        vol.Required("tag_id"): cv.string,
        vol.Required("name"): cv.string,
    }
)
@callback
def ws_tag_rename(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Rename a tag; recipes and filters follow because they use the tag id."""
    _run(
        hass,
        connection,
        msg,
        lambda store: store.library.rename_tag(msg["tag_id"], msg["name"]),
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/tag/delete", vol.Required("tag_id"): cv.string}
)
@callback
def ws_tag_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete a tag and remove it from all recipes. Recipes are kept."""

    def _delete(store: RecipeStore) -> dict[str, int]:
        return {"affected": store.library.delete_tag(msg["tag_id"])}

    _run(hass, connection, msg, _delete)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/image/upload",
        # The photo, base64 encoded. The card shrinks it before sending.
        vol.Required("data"): cv.string,
    }
)
@websocket_api.async_response
async def ws_image_upload(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Store a photo and return its file name, to be used in recipe/save."""
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    try:
        data, extension = await hass.async_add_executor_job(decode_upload, msg["data"])
        name = await hass.async_add_executor_job(store.images.save, data, extension)
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    except OSError:
        _LOGGER.exception("Could not store the uploaded photo")
        connection.send_error(msg["id"], "write_failed", "Could not store the photo")
        return
    connection.send_result(msg["id"], {"image": name})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/image/discard", vol.Required("image"): cv.string}
)
@websocket_api.async_response
async def ws_image_discard(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete an uploaded photo that was not saved with a recipe.

    A photo that a recipe uses is never deleted by this command.
    """
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    try:
        name = check_image_name(msg["image"])
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    await store.async_release_image(name)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/image/sign",
        vol.Required("images"): vol.All(
            [cv.string], vol.Length(min=1, max=MAX_SIGN_IMAGES)
        ),
    }
)
@callback
def ws_image_sign(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return signed addresses for photos, to be used in an <img> tag.

    The answer is ``{"images": {<file name>: <signed path>}, "expires_in":
    <seconds>}``. Each path only works for its own photo and for the user of
    this connection, until it expires or Home Assistant restarts. The signing
    is the one of Home Assistant (``async_sign_path``). A name that is not a
    photo file name refuses the whole command.
    """
    if _store_or_error(hass, connection, msg) is None:
        return
    names = dict.fromkeys(msg["images"])
    if not all(IMAGE_NAME_RE.match(name) for name in names):
        error = InvalidDataError("image is not valid")
        connection.send_error(msg["id"], error.code, str(error))
        return
    lifetime = timedelta(seconds=IMAGE_SIGN_VALID)
    signed = {
        name: async_sign_path(
            hass,
            f"{IMAGE_URL_BASE}/{name}",
            lifetime,
            refresh_token_id=connection.refresh_token_id,
        )
        for name in names
    }
    connection.send_result(
        msg["id"], {"images": signed, "expires_in": IMAGE_SIGN_VALID}
    )


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/import/url", vol.Required("url"): cv.string}
)
@websocket_api.async_response
async def ws_import_url(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Read a recipe from a web page and return it as a draft (nothing is saved).

    The returned ``image`` is a stored photo that is not used yet: save it with
    the recipe or release it with ``image/discard``.
    """
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    try:
        async with store.import_slots:
            draft = await async_import_url(hass, store, msg["url"])
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], with_offer(hass, draft))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/import/text",
        vol.Optional("text", default=""): cv.string,
        vol.Optional("image", default=""): cv.string,
    }
)
@websocket_api.async_response
async def ws_import_text(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Read a recipe from pasted text and/or an uploaded picture with an AI.

    ``image`` is a file name from ``image/upload``. The picture is only read:
    it does not become the photo of the recipe, and releasing it with
    ``image/discard`` afterwards is up to the caller. The answer is a draft,
    nothing is saved.
    """
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    try:
        async with store.import_slots:
            draft = await async_import_text(hass, store, msg["text"], msg["image"])
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], with_offer(hass, draft))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/import/translate",
        vol.Required("title"): cv.string,
        vol.Optional("time", default=""): cv.string,
        vol.Optional("servings", default=""): cv.string,
        vol.Optional("ingredients", default=list): [cv.string],
        vol.Optional("steps", default=list): [cv.string],
        vol.Optional("notes", default=""): cv.string,
    }
)
@websocket_api.async_response
async def ws_import_translate(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Translate the text of a recipe draft into the preferred language with an AI.

    The card asks the user first, because the text goes to the provider of the
    AI and the translation costs. The answer has ``title``, ``time``,
    ``servings``, ``ingredients``, ``steps`` and ``notes`` translated and
    ``language``, the language it was translated into. Nothing is saved.
    """
    if (store := _store_or_error(hass, connection, msg)) is None:
        return
    target = preferred_language(hass)
    try:
        recipe = clean_for_translation(msg)
        async with store.import_slots:
            translated = await async_translate(hass, recipe, target)
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], {**translated, "language": target})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/todo/add",
        # The ingredients to put on the shopping list, one item each.
        vol.Required("items"): [cv.string],
    }
)
@websocket_api.async_response
async def ws_todo_add(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add ingredients to the shopping list chosen in the settings, one item each.

    The card does not say which list: it is always the chosen one. The answer is
    ``{"added": <count>, "failed": [<items the list did not take>]}``. It is an
    error if no list is chosen (``todo_not_configured``), the chosen list is not
    available (``todo_unavailable``) or takes none of the items (``todo_failed``).
    """
    if _store_or_error(hass, connection, msg) is None:
        return
    try:
        entity_id = configured_list(hass)
        items = clean_items(msg["items"])
        # Like every command, this is open to all users, so the call carries no
        # user (no permission check) and only points back to the request.
        context = Context(parent_id=connection.context(msg).id)
        result = await async_add_items(hass, entity_id, items, context)
    except LibraryError as err:
        connection.send_error(msg["id"], err.code, str(err))
        return
    connection.send_result(msg["id"], result)
