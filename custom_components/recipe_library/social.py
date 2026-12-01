"""Links of social media: which platform, where the text of a post is found.

Pure Python without Home Assistant imports. Recipes on social media mostly
stand in the text of the post (the caption of a video, the text of a tweet).
Where a platform offers an official embedding interface (oEmbed) that works
without an account, it is used to read that text. Everything else goes through
the preview data that every page names for sharing (see
``importer.page_meta_text``).

The video itself is not read: nothing is downloaded, and only YouTube links
can be handed to an AI directly (see ``video``).
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

from .ai_recipe import MAX_TEXT, page_to_text
from .library import MAX_SOURCE, LibraryError

# A text shorter than this is no recipe, so the AI is not asked.
MIN_POST_TEXT = 40
MAX_OEMBED_BYTES = 256 * 1024
# Version of the Graph API of Meta, which serves the oEmbed of Instagram and
# Facebook (no access token is needed for it).
GRAPH_VERSION = "v25.0"

PLATFORM_TIKTOK = "tiktok"
PLATFORM_INSTAGRAM = "instagram"
PLATFORM_FACEBOOK = "facebook"
PLATFORM_X = "x"
PLATFORM_THREADS = "threads"
PLATFORM_PINTEREST = "pinterest"
PLATFORM_REDDIT = "reddit"
PLATFORM_BLUESKY = "bluesky"

_PLATFORM_HOSTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (PLATFORM_TIKTOK, ("tiktok.com",)),
    (PLATFORM_INSTAGRAM, ("instagram.com", "instagr.am")),
    (PLATFORM_FACEBOOK, ("facebook.com", "fb.com", "fb.watch", "fb.me")),
    (PLATFORM_X, ("x.com", "twitter.com")),
    (PLATFORM_THREADS, ("threads.net", "threads.com")),
    (PLATFORM_PINTEREST, ("pin.it",)),
    (PLATFORM_REDDIT, ("reddit.com", "redd.it")),
    (PLATFORM_BLUESKY, ("bsky.app",)),
)
# pinterest.com, pinterest.de, pinterest.co.uk, ...
_PINTEREST_RE = re.compile(r"(?:^|\.)pinterest\.[a-z]{2,3}(?:\.[a-z]{2})?$")
# Platforms whose oEmbed is used.
_OEMBED_PLATFORMS = frozenset(
    {PLATFORM_TIKTOK, PLATFORM_INSTAGRAM, PLATFORM_FACEBOOK, PLATFORM_X}
)
_SHORT_HOSTS = frozenset(
    {"vm.tiktok.com", "vt.tiktok.com", "fb.watch", "fb.me", "pin.it", "redd.it"}
)
# The only parts of a Facebook address that say which post is meant.
_FACEBOOK_QUERY = ("v", "story_fbid", "id", "fbid", "set")
_FACEBOOK_VIDEO_RE = re.compile(r"/(?:videos?|reels?|watch)(?:/|$)")


class PostUnreadableError(LibraryError):
    """Nothing of the post could be read: not public, or access is refused."""

    code = "post_failed"


class PostNoRecipeError(LibraryError):
    """The text of the post holds no recipe, for example because it is in the video."""

    code = "no_recipe_post"


def _split(url: str) -> tuple[str, str, str, str] | None:
    """Return ``(host, path, query, scheme)`` of an address, or ``None``."""
    text = url.strip() if isinstance(url, str) else ""
    if not text:
        return None
    if "://" not in text:
        text = f"https://{text}"
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").lower()
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    return host, parts.path, parts.query, parts.scheme


def _on(host: str, domain: str) -> bool:
    return host == domain or host.endswith(f".{domain}")


def platform(url: str) -> str | None:
    """Return the social media platform a link belongs to, or ``None``."""
    parts = _split(url)
    if parts is None:
        return None
    host = parts[0]
    for name, domains in _PLATFORM_HOSTS:
        if any(_on(host, domain) for domain in domains):
            return name
    return PLATFORM_PINTEREST if _PINTEREST_RE.search(host) else None


def has_oembed(url: str) -> bool:
    """Return whether the platform of a link offers an oEmbed that is used."""
    return platform(url) in _OEMBED_PLATFORMS


def is_short_link(url: str) -> bool:
    """Return whether a link is one of the short forms that only redirect.

    The address of the post is only known after following it.
    """
    parts = _split(url)
    if parts is None:
        return False
    host, path, _query, _scheme = parts
    if host in _SHORT_HOSTS:
        return True
    kind = platform(url)
    if kind == PLATFORM_TIKTOK:
        return path.startswith("/t/")
    return kind in (PLATFORM_INSTAGRAM, PLATFORM_FACEBOOK) and path.startswith(
        "/share/"
    )


def is_post_address(url: str) -> bool:
    """Return whether an address names a post of a known platform.

    A short link, a login page or the home page of a platform do not.
    """
    parts = _split(url)
    return (
        parts is not None
        and platform(url) is not None
        and bool(parts[1].strip("/"))
        and not is_short_link(url)
        and not is_login_page(url)
    )


def is_login_page(url: str) -> bool:
    """Return whether an address is the login page of a platform."""
    parts = _split(url)
    if parts is None:
        return False
    path = parts[1].lower().rstrip("/")
    return path in ("/login", "/accounts/login", "/i/flow/login") or path.startswith(
        ("/login/", "/accounts/login/")
    )


def clean_post_url(url: str) -> str:
    """Return the address of a post without tracking: scheme, host and path.

    Share links carry identifiers of the person who shared them. Only the parts
    that name the post stay (for Facebook some parameters, for the others
    none). An empty string means that the address is too long to be kept or
    holds blanks.
    """
    parts = _split(url)
    if parts is None:
        return ""
    host, path, query, _scheme = parts
    kept = ""
    if platform(url) == PLATFORM_FACEBOOK:
        wanted = [pair for pair in parse_qsl(query) if pair[0] in _FACEBOOK_QUERY]
        kept = urlencode(wanted)
    cleaned = urlunsplit(("https", host, path, kept, ""))
    if len(cleaned) > MAX_SOURCE or re.search(r"\s", cleaned):
        return ""
    return cleaned


def oembed_url(url: str) -> str | None:
    """Return the address of the oEmbed of a post, or ``None`` if there is none."""
    kind = platform(url)
    target = clean_post_url(url)
    if kind not in _OEMBED_PLATFORMS or not target:
        return None
    parameter = quote(target, safe="")
    if kind == PLATFORM_TIKTOK:
        return f"https://www.tiktok.com/oembed?url={parameter}"
    if kind == PLATFORM_X:
        return f"https://publish.x.com/oembed?omit_script=true&url={parameter}"
    base = f"https://graph.facebook.com/{GRAPH_VERSION}"
    if kind == PLATFORM_INSTAGRAM:
        return f"{base}/instagram_oembed?omitscript=true&url={parameter}"
    parts = _split(url)
    path = parts[1].lower() if parts else ""
    video = parts is not None and (
        parts[0].endswith("fb.watch") or _FACEBOOK_VIDEO_RE.search(path)
    )
    endpoint = "oembed_video" if video else "oembed_post"
    return f"{base}/{endpoint}?omitscript=true&url={parameter}"


def oembed_text(body: bytes | str) -> tuple[str, str]:
    """Return ``(text of the post, address of its thumbnail)`` from an oEmbed answer.

    Either can be empty. The text is limited in length. The ``html`` of the
    answer is only read for its text, it is never handed on.
    """
    try:
        data: Any = json.loads(body)
    except ValueError:
        return "", ""
    if not isinstance(data, dict):
        return "", ""
    title = data.get("title")
    title = " ".join(title.split()) if isinstance(title, str) else ""
    markup = data.get("html")
    html_text = page_to_text(markup, MAX_TEXT) if isinstance(markup, str) else ""
    # TikTok names the caption as the title. The markup holds the caption too,
    # together with the name of the person and of the sound.
    text = title if len(title) >= MIN_POST_TEXT else (html_text or title)
    text = text[:MAX_TEXT]
    thumbnail = data.get("thumbnail_url")
    if not (
        isinstance(thumbnail, str)
        and thumbnail.lower().startswith(("http://", "https://"))
        and len(thumbnail) <= MAX_SOURCE
    ):
        thumbnail = ""
    return text, thumbnail


def describe_answer(body: bytes | str) -> str:
    """Describe an oEmbed answer in a few harmless words, for the log.

    Only the names of the fields and a short message are given, never the
    content, so that the log says why an answer was no use.
    """
    try:
        data: Any = json.loads(body)
    except ValueError:
        return f"not JSON, {len(body)} characters"
    if not isinstance(data, dict):
        return "JSON, but not an object"
    names = ", ".join(sorted(str(key)[:30] for key in data)[:12]) or "no fields"
    note = next(
        (
            data[key]
            for key in ("message", "error", "error_message", "msg", "status_msg")
            if isinstance(data.get(key), str)
        ),
        "",
    )
    note = " ".join(note.split())[:80]
    return f"fields: {names}" + (f"; message: {note}" if note else "")
