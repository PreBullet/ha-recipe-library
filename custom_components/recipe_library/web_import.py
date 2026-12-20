"""Import a recipe draft from a web page, a YouTube video or a social media post."""

from __future__ import annotations

import asyncio
import logging
from typing import Any
from urllib.parse import urlsplit

from homeassistant.core import HomeAssistant

from .ai_import import async_read_recipe
from .ai_recipe import (
    KIND_PAGE,
    KIND_POST,
    MAX_TEXT,
    MIN_PAGE_TEXT,
    AiUnavailableError,
    page_to_text,
)
from .ai_video import async_read_video, gemini_credentials
from .fetch import (
    PageTooLargeError,
    check_url,
    fetch,
    fetch_image,
    fetch_page,
    resolve,
)
from .importer import NoRecipeError, page_meta_text, page_picture_urls, parse_recipe
from .library import LibraryError
from .social import (
    MAX_OEMBED_BYTES,
    MIN_POST_TEXT,
    PostNoRecipeError,
    PostUnreadableError,
    clean_post_url,
    describe_answer,
    has_oembed,
    is_login_page,
    is_post_address,
    is_short_link,
    oembed_text,
    oembed_url,
    platform,
)
from .storage import RecipeStore
from .translation import preferred_language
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

EMBED_TIMEOUT = 10  # seconds for the oEmbed of a post
PAGE_TIMEOUT = 15  # seconds for the page of a post
RESOLVE_TIMEOUT = 10  # seconds for following a short link


async def async_import_url(
    hass: HomeAssistant, store: RecipeStore, url: str
) -> dict[str, Any]:
    """Return a recipe draft for a web page, a YouTube video or a social media post.

    The recipe is read from the structured data of the page. A page without it
    is read by an AI Task entity instead, if one can be used. A YouTube link
    is watched by Gemini (see ``ai_video``, it needs the API key of the user),
    together with its description, and its thumbnail becomes the picture. The
    text of a post of a social media platform is read by an AI Task entity (see
    ``_async_read_post``), and the draft has ``post`` set. The draft has the
    fields of a recipe (without tags), ``ai`` (whether an AI read it) and
    ``image_issue``, which says why there is no picture (see the constants
    above). A video draft also has ``description_issue``, which is empty or
    ``missing`` if the description could not be read. The picture is stored
    like an upload that is not saved yet: the card either saves it with the
    recipe or discards it, and a leftover is removed after 24 hours. Raises
    ``LibraryError`` with a code the card can show.
    """
    # Pages are asked for in the preferred language, many sites have a version.
    language = preferred_language(hass)
    if video_id := youtube_id(url):
        gemini_credentials(hass)  # fails early, before anything is loaded
        description = await _async_description(video_id, language)
        draft = await async_read_video(hass, video_id, description)
        draft["description_issue"] = "" if description else ISSUE_NO_DESCRIPTION
        draft["image"], draft["image_issue"] = await _async_store_picture(
            hass, store, thumbnail_urls(video_id), canonical_url(video_id), language
        )
        return draft
    if has_oembed(url):
        return await _async_read_post(hass, store, url, language)
    text, page_url = await fetch_page(url, language)
    try:
        draft = await hass.async_add_executor_job(parse_recipe, text, page_url)
        draft["ai"] = False
        image_urls = draft.pop("image_urls")
    except NoRecipeError as no_recipe:
        draft, image_urls = await _async_read_with_ai(
            hass, text, page_url, no_recipe, social=platform(url) is not None
        )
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
    hass: HomeAssistant,
    page: str,
    page_url: str,
    no_recipe: NoRecipeError,
    *,
    social: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Read a page without structured data with an AI: ``(draft, pictures)``.

    Without a usable AI the page simply has no recipe for us, which is what
    ``no_recipe`` says. A page of a social media platform that holds no
    recipe says so as a post (``social``), because the recipe may be in the
    video.
    """
    missing: LibraryError = (
        PostNoRecipeError("no recipe in the post") if social else no_recipe
    )
    page_text = await hass.async_add_executor_job(page_to_text, page)
    if len(page_text) < MIN_PAGE_TEXT:
        # Pages that only show their content after JavaScript has run still
        # name a text for sharing. A post is short, which is no reason to
        # refuse it.
        meta_text = await hass.async_add_executor_job(page_meta_text, page)
        if len(meta_text) > len(page_text):
            page_text = meta_text
    if len(page_text) < (MIN_POST_TEXT if social else MIN_PAGE_TEXT):
        raise missing
    try:
        draft = await async_read_recipe(
            hass, kind=KIND_PAGE, text=page_text, source=page_url
        )
    except AiUnavailableError:
        raise no_recipe from None
    except NoRecipeError:
        raise missing from None
    pictures = await hass.async_add_executor_job(page_picture_urls, page, page_url)
    return draft, pictures


async def _async_read_post(
    hass: HomeAssistant, store: RecipeStore, url: str, language: str
) -> dict[str, Any]:
    """Read the text of a post (Instagram, Facebook, X, TikTok) with an AI.

    The text comes from the official embedding interface of the platform
    (oEmbed), which works without an account, or else from the preview data of
    the page. The video itself is not read. Everything that goes wrong while
    loading is logged and means "no text", only a post without any readable
    text raises ``PostUnreadableError`` and one without a recipe
    ``PostNoRecipeError``. Short links are followed first, because the post
    is only known afterwards.
    """
    check_url(url)  # like for every address: nothing odd goes any further
    page = ""
    final = url
    loaded = False
    if is_short_link(url):
        # Only the redirect is wanted: platforms often refuse the page behind
        # it, and their embed interfaces do not take short links.
        final = await _async_resolve(url, language)
        if final == url:
            page, final = await _async_page(url, language)
            loaded = True
    text, thumbnail = await _async_embed(final, language)
    embedded = final
    if not loaded and (len(text) < MIN_POST_TEXT or not thumbnail):
        # The page names a preview text and picture for sharing.
        page, final = await _async_page(final, language)
        if not text and page and clean_post_url(final) != clean_post_url(embedded):
            text, thumbnail = await _async_embed(final, language)
    if len(text) < MIN_POST_TEXT and page:
        meta_text = await hass.async_add_executor_job(page_meta_text, page)
        if not meta_text:
            _LOGGER.info("The page of the post %s names no text", final)
        text = meta_text or text
    text = text.strip()[:MAX_TEXT]
    if not text:
        _LOGGER.info(
            "Nothing of the post %s could be read (page %s)",
            final,
            "loaded" if page else "not loaded",
        )
        raise PostUnreadableError("nothing of the post could be read")
    if len(text) < MIN_POST_TEXT:
        raise PostNoRecipeError("the text of the post is too short for a recipe")
    # A short link leads to the post, which is the better source.
    kept = final if is_short_link(url) else url
    try:
        draft = await async_read_recipe(
            hass, kind=KIND_POST, text=text, source=clean_post_url(kept)
        )
    except NoRecipeError:
        raise PostNoRecipeError("no recipe in the text of the post") from None
    pictures = [thumbnail] if thumbnail else []
    if page:
        pictures += await hass.async_add_executor_job(page_picture_urls, page, final)
    draft["post"] = True
    draft["image"], draft["image_issue"] = await _async_store_picture(
        hass, store, pictures, final, language
    )
    return draft


async def _async_resolve(url: str, language: str) -> str:
    """Return the post that a short link leads to, or the link if it fails.

    Nothing is loaded from the post itself. A link that has expired often
    leads to the home page of the platform, which is no post.
    """
    try:
        target = await resolve(
            url, language, timeout=RESOLVE_TIMEOUT, stop=is_post_address
        )
    except LibraryError as err:
        _LOGGER.info("The short link %s was not followed: %s", url, err)
        return url
    if not is_post_address(target):
        parts = urlsplit(target)
        _LOGGER.info(
            "The short link %s leads to %s%s, which is no post (expired?)",
            url,
            parts.hostname,
            parts.path,
        )
        return url
    return target


async def _async_embed(url: str, language: str) -> tuple[str, str]:
    """Return ``(text, thumbnail)`` from the oEmbed of a post, or empty texts."""
    endpoint = oembed_url(url)
    if endpoint is None:
        return "", ""
    try:
        answer = await fetch(
            endpoint,
            accept="application/json",
            max_bytes=MAX_OEMBED_BYTES,
            language=language,
            timeout=EMBED_TIMEOUT,
        )
    except LibraryError as err:
        _LOGGER.info("The embed data of the post %s was not loaded: %s", url, err)
        return "", ""
    body = answer.body.decode(answer.charset or "utf-8", "replace")
    text, thumbnail = oembed_text(body)
    if not text:
        _LOGGER.info(
            "The embed data of the post %s holds no text (%s)",
            url,
            describe_answer(body),
        )
    return text, thumbnail


async def _async_page(url: str, language: str) -> tuple[str, str]:
    """Return ``(page, final address)`` of a post, an empty page if it fails.

    Platforms often show a login page or refuse the access, which is no reason
    to stop: the embed data may have been enough. A login page says nothing
    about the post, so it counts as no page and the address stays.
    """
    try:
        page, final = await fetch_page(url, language, timeout=PAGE_TIMEOUT)
    except LibraryError as err:
        _LOGGER.info("The page of the post %s was not loaded: %s", url, err)
        return "", url
    if is_login_page(final):
        _LOGGER.info("The page of the post %s asks for a login", url)
        return "", url
    return page, final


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
