"""Import a recipe draft from a web page or a YouTube video."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.core import HomeAssistant

from .ai_import import async_read_recipe
from .ai_recipe import KIND_PAGE, MIN_PAGE_TEXT, AiUnavailableError, page_to_text
from .ai_video import async_read_video, gemini_client
from .fetch import PageTooLargeError, fetch_image, fetch_page
from .importer import NoRecipeError, page_picture_urls, parse_recipe
from .library import LibraryError
from .storage import RecipeStore
from .video import canonical_url, description_from_page, thumbnail_urls, youtube_id

_LOGGER = logging.getLogger(__name__)

# What the card is told when the draft has no picture. An empty string means
# that the picture was imported.
ISSUE_NOT_FOUND = "not_found"  # the page names no picture
ISSUE_TOO_LARGE = "too_large"  # the picture is larger than the limit
ISSUE_FAILED = "download_failed"  # the picture could not be loaded or used

PICTURE_BUDGET = 20  # seconds for all picture attempts together

# The description of a video is read from its watch page. Without the cookie
# of an accepted consent notice, YouTube answers requests from some regions with
# that notice instead of the page. The cookie is a fixed value, only sent to
# YouTube, and nothing YouTube sets is kept.
YOUTUBE_CONSENT = ("youtube.com", "SOCS=CAI")
DESCRIPTION_TIMEOUT = 10  # seconds
ISSUE_NO_DESCRIPTION = "missing"  # the description of a video could not be read


async def async_import_url(
    hass: HomeAssistant, store: RecipeStore, url: str
) -> dict[str, Any]:
    """Return a recipe draft for a web page or a YouTube video.

    The recipe is read from the structured data of the page. A page without it
    is read by an AI Task entity instead, if one can be used. A YouTube link
    is watched by Gemini (see ``ai_video``), together with its description,
    and its thumbnail becomes the picture. The draft has the
    fields of a recipe (without tags), ``ai`` (whether an AI read it) and
    ``image_issue``, which says why there is no picture (see the constants
    above). A video draft also has ``description_issue``, which is empty or
    ``missing`` if the description could not be read. The picture is stored
    like an upload that is not saved yet: the card either saves it with the
    recipe or discards it, and a leftover is removed after 24 hours. Raises
    ``LibraryError`` with a code the card can show.
    """
    language = hass.config.language
    if video_id := youtube_id(url):
        gemini_client(hass)  # fails early, before anything is loaded
        description = await _async_description(video_id, language)
        draft = await async_read_video(hass, video_id, description)
        draft["description_issue"] = "" if description else ISSUE_NO_DESCRIPTION
        draft["image"], draft["image_issue"] = await _async_store_picture(
            hass, store, thumbnail_urls(video_id), canonical_url(video_id), language
        )
        return draft
    text, page_url = await fetch_page(url, language)
    try:
        draft = await hass.async_add_executor_job(parse_recipe, text, page_url)
        draft["ai"] = False
        image_urls = draft.pop("image_urls")
    except NoRecipeError as no_recipe:
        draft, image_urls = await _async_read_with_ai(hass, text, page_url, no_recipe)
    draft["image"], draft["image_issue"] = await _async_store_picture(
        hass, store, image_urls, page_url, language
    )
    return draft


async def _async_description(video_id: str, language: str) -> str:
    """Return the description of a video, or an empty string.

    Without it the video is still read, so nothing here raises.
    """
    try:
        page, _ = await fetch_page(
            canonical_url(video_id),
            language,
            timeout=DESCRIPTION_TIMEOUT,
            cookie=YOUTUBE_CONSENT,
        )
    except LibraryError as err:
        _LOGGER.info("The page of the video %s was not loaded: %s", video_id, err)
        return ""
    description = description_from_page(page, video_id)
    if not description:
        _LOGGER.info("The page of the video %s holds no description", video_id)
    return description


async def _async_read_with_ai(
    hass: HomeAssistant, page: str, page_url: str, no_recipe: NoRecipeError
) -> tuple[dict[str, Any], list[str]]:
    """Read a page without structured data with an AI: ``(draft, pictures)``.

    Without a usable AI the page simply has no recipe for us, which is what
    ``no_recipe`` says.
    """
    page_text = await hass.async_add_executor_job(page_to_text, page)
    if len(page_text) < MIN_PAGE_TEXT:
        raise no_recipe
    try:
        draft = await async_read_recipe(
            hass, kind=KIND_PAGE, text=page_text, source=page_url
        )
    except AiUnavailableError:
        raise no_recipe from None
    pictures = await hass.async_add_executor_job(page_picture_urls, page, page_url)
    return draft, pictures


async def _async_store_picture(
    hass: HomeAssistant,
    store: RecipeStore,
    urls: list[str],
    page_url: str,
    language: str,
) -> tuple[str, str]:
    """Download the picture of a recipe: ``(file name, issue)``.

    The addresses are tried one after the other until one works. A recipe
    without picture is fine, so nothing here raises.
    """
    if not urls:
        return "", ISSUE_NOT_FOUND
    loop = asyncio.get_running_loop()
    deadline = loop.time() + PICTURE_BUDGET
    issue = ""
    for url in urls:
        remaining = deadline - loop.time()
        if remaining < 1:
            issue = issue or ISSUE_FAILED
            break
        try:
            data, extension = await fetch_image(
                url, language, referer=page_url, timeout=remaining
            )
            name = await hass.async_add_executor_job(store.images.save, data, extension)
        except (LibraryError, OSError) as err:
            _LOGGER.debug("Recipe picture %s was not imported: %s", url, err)
            # The first problem is the one that is reported.
            issue = issue or (
                ISSUE_TOO_LARGE if isinstance(err, PageTooLargeError) else ISSUE_FAILED
            )
            continue
        return name, ""
    return "", issue
