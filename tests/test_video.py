"""Tests for recognising YouTube links."""

import pytest

from custom_components.recipe_library.video import (
    MAX_DESCRIPTION,
    canonical_url,
    description_from_page,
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


# -- the description of a video, read from its watch page


def page(details: str, video_id: str = ID, before: str = "", after: str = "") -> str:
    """A watch page: a player response with the details of one video."""
    return (
        "<html><head><title>x</title></head><body>"
        f"{before}<script>var ytInitialPlayerResponse = "
        f'{{"playabilityStatus":{{"status":"OK"}},"videoDetails":{{"videoId":"{video_id}",'
        f'"title":"Pasta","lengthSeconds":"60","keywords":["a","b"],'
        f'"channelId":"UC1","isOwnerViewingPageVideo":false,{details},'
        f'"isCrawlable":true,"thumbnail":{{"thumbnails":[]}}}}}};</script>{after}'
        "</body></html>"
    )


def test_the_description_is_read_from_the_page() -> None:
    html = page('"shortDescription":"Zutaten:\\n200 g Mehl\\n2 Eier"')

    assert description_from_page(html, ID) == "Zutaten:\n200 g Mehl\n2 Eier"


def test_escapes_in_the_description_are_decoded() -> None:
    escaped = 'Salz \\u0026 Pfeffer, \\"frisch\\", 1\\/2 TL \\ud83c\\udf5d'
    html = page(f'"shortDescription":"{escaped}"')

    assert (
        description_from_page(html, ID) == 'Salz & Pfeffer, "frisch", 1/2 TL \U0001f35d'
    )


def test_line_breaks_are_made_uniform_and_controls_are_dropped() -> None:
    html = page('"shortDescription":"a\\r\\nb\\rc\\u0000d\\u0007e\\tf"')

    assert description_from_page(html, ID) == "a\nb\ncde\tf"


def test_the_description_is_trimmed_and_cut() -> None:
    long = "x" * (MAX_DESCRIPTION + 500)
    html = page(f'"shortDescription":"  \\n{long}\\n  "')

    assert description_from_page(html, ID) == "x" * MAX_DESCRIPTION


def test_a_page_with_other_spacing_still_works() -> None:
    html = (
        '<script>{"videoDetails" : { "videoId" : "' + ID + '", "title": "x", '
        '"shortDescription" : "Mehl" }}</script>'
    )

    assert description_from_page(html, ID) == "Mehl"


def test_only_the_details_of_this_video_count() -> None:
    other = page('"shortDescription":"Not this one"', video_id="aaaaaaaaaaa")

    assert description_from_page(other, ID) == ""


def test_a_description_elsewhere_on_the_page_is_not_taken() -> None:
    # A related video with a description of its own, before and after.
    stray = '{"videoDetails":{"videoId":"bbbbbbbbbbb","shortDescription":"Stray"}}'
    html = page('"shortDescription":"Mine"', before=stray, after=stray)

    assert description_from_page(html, ID) == "Mine"


def test_the_description_has_to_follow_the_details() -> None:
    far = " " * 40000
    html = (
        '<script>{"videoDetails":{"videoId":"'
        + ID
        + '"'
        + far
        + ',"shortDescription":"too far away"}}</script>'
    )

    assert description_from_page(html, ID) == ""


@pytest.mark.parametrize(
    "html",
    [
        "",
        "<html><body>Before you continue to YouTube</body></html>",
        page('"title2":"no description here"'),
        page('"shortDescription":""'),
        page('"shortDescription":"   "'),
        page('"shortDescription":"broken \\u12"'),
    ],
)
def test_a_page_without_a_usable_description_gives_nothing(html: str) -> None:
    assert description_from_page(html, ID) == ""
