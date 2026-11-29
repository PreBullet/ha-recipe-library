"""Recognise YouTube links (pure Python, no Home Assistant imports).

Only the 11 character video id of a link is used further on: the address that
goes to the AI and the address of the thumbnail are built from it. Nothing else
of what the user typed (parameters, playlists, tracking) is passed on.
"""

from __future__ import annotations

import json
import re
from urllib.parse import parse_qs, urlsplit

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")

_HOSTS = frozenset(
    {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }
)
_SHORT_HOST = "youtu.be"
# Paths of the form /<kind>/<id>
_ID_PATHS = frozenset({"shorts", "live", "embed", "v"})

MAX_DESCRIPTION = 6000  # characters; YouTube itself allows 5000
_DESCRIPTION_RE = re.compile(r'"shortDescription"\s*:\s*"((?:[^"\\]|\\.)*)"')
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
# The details of the video come first, the description a little later.
_WINDOW = 30000


def youtube_id(url: str) -> str | None:
    """Return the video id of a YouTube link, or ``None`` for any other address."""
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or parts.username:
        return None
    if port not in (None, 80, 443):
        return None

    candidate = ""
    segments = [part for part in parts.path.split("/") if part]
    if host == _SHORT_HOST:
        candidate = segments[0] if segments else ""
    elif host in _HOSTS:
        if segments == ["watch"]:
            candidate = (parse_qs(parts.query).get("v") or [""])[0]
        elif len(segments) >= 2 and segments[0] in _ID_PATHS:
            candidate = segments[1]
    return candidate if _ID_RE.match(candidate) else None


def canonical_url(video_id: str) -> str:
    """Return the plain watch address of a video."""
    return f"https://www.youtube.com/watch?v={video_id}"


def thumbnail_urls(video_id: str) -> list[str]:
    """Return the addresses of the thumbnail, the best one first.

    The large one does not exist for every video, the other one always does.
    """
    return [
        f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg",
        f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
    ]


def description_from_page(page: str, video_id: str) -> str:
    """Return the description of a video from the text of its watch page.

    The page carries the details of the video as JSON for the player. Only the
    details of this very video count (a page also names other videos). An empty
    string means that there is none, for example because the page was not the
    watch page but a notice that has to be accepted first.
    """
    anchor = re.search(
        r'"videoDetails"\s*:\s*\{\s*"videoId"\s*:\s*"' + re.escape(video_id) + '"', page
    )
    if anchor is None:
        return ""
    match = _DESCRIPTION_RE.search(page, anchor.end(), anchor.end() + _WINDOW)
    if match is None:
        return ""
    try:
        text = json.loads(f'"{match.group(1)}"')
    except ValueError:
        return ""
    text = _CONTROL_RE.sub("", str(text).replace("\r\n", "\n").replace("\r", "\n"))
    return text.strip()[:MAX_DESCRIPTION]
