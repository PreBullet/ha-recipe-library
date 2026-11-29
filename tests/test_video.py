"""Tests for recognising YouTube links."""

import pytest

from custom_components.recipe_library.video import (
    canonical_url,
    thumbnail_urls,
    youtube_id,
)

ID = "dQw4w9WgXcQ"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={ID}",
        f"https://youtube.com/watch?v={ID}",
        f"http://www.youtube.com/watch?v={ID}",
        f"https://m.youtube.com/watch?v={ID}",
        f"https://music.youtube.com/watch?v={ID}",
        f"https://www.youtube.com/watch?v={ID}&t=42s&list=PL123&si=abc",
        f"https://www.youtube.com/watch?feature=share&v={ID}",
        f"https://youtu.be/{ID}",
        f"https://youtu.be/{ID}?t=10&si=xyz",
        f"https://www.youtube.com/shorts/{ID}",
        f"https://www.youtube.com/live/{ID}?feature=share",
        f"https://www.youtube.com/embed/{ID}",
        f"https://www.youtube-nocookie.com/embed/{ID}",
        f"https://WWW.YOUTUBE.COM/watch?v={ID}",
        f"https://www.youtube.com:443/watch?v={ID}",
        f"  https://youtu.be/{ID}  ",
    ],
)
def test_a_youtube_link_gives_its_video_id(url: str) -> None:
    assert youtube_id(url) == ID


@pytest.mark.parametrize(
    "url",
    [
        "",
        "not a link",
        "https://example.com/watch?v=" + ID,
        f"https://youtube.com.example.com/watch?v={ID}",
        f"https://example.com/https://www.youtube.com/watch?v={ID}",
        f"https://www.youtube.com.evil.test/watch?v={ID}",
        f"https://notyoutube.com/watch?v={ID}",
        f"https://youtu.be.example.com/{ID}",
        f"https://evilyoutu.be/{ID}",
        f"https://fakeyoutube.com/watch?v={ID}",
        f"https://user:pw@www.youtube.com/watch?v={ID}",
        f"https://www.youtube.com:8443/watch?v={ID}",
        f"ftp://www.youtube.com/watch?v={ID}",
        f"www.youtube.com/watch?v={ID}",
        "https://www.youtube.com/watch",
        "https://www.youtube.com/watch?v=",
        "https://www.youtube.com/watch?v=tooshort",
        f"https://www.youtube.com/watch?v={ID}x",
        "https://www.youtube.com/watch?v=has space!",
        "https://www.youtube.com/",
        "https://www.youtube.com/playlist?list=PL12345678901",
        "https://www.youtube.com/channel/UC1234567890123456789012",
        f"https://www.youtube.com/results?search_query={ID}",
        "https://youtu.be/",
        "https://www.youtube.com:bad/watch?v=" + ID,
    ],
)
def test_anything_else_is_not_a_video(url: str) -> None:
    assert youtube_id(url) is None


@pytest.mark.parametrize("video_id", ["a" * 11, "A-_0123456Z"])
def test_the_ids_of_youtube_are_letters_digits_dash_and_underscore(
    video_id: str,
) -> None:
    assert youtube_id(f"https://youtu.be/{video_id}") == video_id


def test_only_the_id_is_passed_on() -> None:
    url = f"https://www.youtube.com/watch?v={ID}&t=42s&list=PL123&si=tracking"
    assert canonical_url(youtube_id(url) or "") == (
        f"https://www.youtube.com/watch?v={ID}"
    )


def test_the_thumbnail_comes_from_youtube_the_large_one_first() -> None:
    assert thumbnail_urls(ID) == [
        f"https://i.ytimg.com/vi/{ID}/maxresdefault.jpg",
        f"https://i.ytimg.com/vi/{ID}/hqdefault.jpg",
    ]
