"""Tests for recognising social media links and reading the text of a post."""

import json
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest

from custom_components.recipe_library.importer import page_meta_text
from custom_components.recipe_library.library import MAX_SOURCE
from custom_components.recipe_library.social import (
    MIN_POST_TEXT,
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

CAPTION = "Cremige Tomatenpasta: 200 g Pasta, 1 Dose Tomaten, 1 Zwiebel #pasta"


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.tiktok.com/@koch/video/7000000000000000001", "tiktok"),
        ("https://tiktok.com/@koch/video/7000000000000000001", "tiktok"),
        ("https://vm.tiktok.com/ZMabc123/", "tiktok"),
        ("https://m.tiktok.com/v/7000000000000000001.html", "tiktok"),
        ("https://www.instagram.com/reel/Cabc123/", "instagram"),
        ("https://instagram.com/p/Cabc123/?igsh=xyz", "instagram"),
        ("https://instagr.am/p/Cabc123/", "instagram"),
        ("https://www.facebook.com/koch/videos/123456789", "facebook"),
        ("https://m.facebook.com/story.php?story_fbid=1&id=2", "facebook"),
        ("https://fb.watch/abc123/", "facebook"),
        ("https://x.com/koch/status/1234567890", "x"),
        ("https://twitter.com/koch/status/1234567890", "x"),
        ("https://mobile.twitter.com/koch/status/1234567890", "x"),
        ("https://www.threads.net/@koch/post/Cabc123", "threads"),
        ("https://www.pinterest.com/pin/123456789/", "pinterest"),
        ("https://www.pinterest.de/pin/123456789/", "pinterest"),
        ("https://www.pinterest.co.uk/pin/123456789/", "pinterest"),
        ("https://pin.it/abc123", "pinterest"),
        ("https://www.reddit.com/r/recipes/comments/abc/pasta/", "reddit"),
        ("https://bsky.app/profile/koch.bsky.social/post/abc", "bluesky"),
        ("tiktok.com/@koch/video/7000000000000000001", "tiktok"),  # no scheme
        ("  https://x.com/koch/status/1  ", "x"),
        ("HTTPS://WWW.TIKTOK.COM/@koch/video/1", "tiktok"),
    ],
)
def test_the_platform_of_a_link_is_recognised(url: str, expected: str) -> None:
    assert platform(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://recipes.example/pasta",
        "https://www.chefkoch.de/rezepte/1/pasta.html",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        # look-alikes
        "https://nottiktok.com/@koch/video/1",
        "https://tiktok.com.example.com/@koch/video/1",
        "https://example.com/tiktok.com/@koch",
        "https://example.com/?u=https://x.com/koch/status/1",
        "https://pinterest.example.com/pin/1",
        "https://notpinterest.com/pin/1",
        "https://xx.com/koch/status/1",
        "ftp://x.com/koch/status/1",
        "javascript:alert(1)",
        "http://[::1",
        "",
        "   ",
        "not a link",
    ],
)
def test_other_links_are_no_social_media(url: str) -> None:
    assert platform(url) is None
    assert not has_oembed(url)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.tiktok.com/@koch/video/1", True),
        ("https://www.instagram.com/reel/Cabc/", True),
        ("https://www.facebook.com/koch/videos/1", True),
        ("https://x.com/koch/status/1", True),
        ("https://www.threads.net/@koch/post/Cabc", False),
        ("https://www.pinterest.com/pin/1/", False),
        ("https://www.reddit.com/r/recipes/comments/abc/x/", False),
        ("https://recipes.example/pasta", False),
    ],
)
def test_only_some_platforms_have_an_embed_interface(url: str, expected: bool) -> None:
    assert has_oembed(url) is expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://vm.tiktok.com/ZMabc123/", True),
        ("https://vt.tiktok.com/ZSabc123/", True),
        ("https://www.tiktok.com/t/ZTabc123/", True),
        ("https://fb.watch/abc123/", True),
        ("https://fb.me/abc123", True),
        ("https://www.facebook.com/share/v/abc123/", True),
        ("https://www.facebook.com/share/p/abc123/", True),
        ("https://www.instagram.com/share/abc123", True),
        ("https://pin.it/abc123", True),
        ("https://redd.it/abc123", True),
        ("https://www.tiktok.com/@koch/video/1", False),
        ("https://www.instagram.com/reel/Cabc/", False),
        ("https://x.com/koch/status/1", False),
        ("https://recipes.example/share/abc", False),
        ("https://recipes.example/t/abc", False),
        ("", False),
    ],
)
def test_short_links_are_recognised(url: str, expected: bool) -> None:
    assert is_short_link(url) is expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.instagram.com/accounts/login/?next=/p/abc/", True),
        ("https://www.instagram.com/accounts/login", True),
        ("https://www.facebook.com/login/?next=x", True),
        ("https://www.facebook.com/login.php?next=x", False),
        ("https://x.com/i/flow/login?redirect_after_login=x", True),
        ("https://www.instagram.com/reel/Cabc/", False),
        ("https://www.tiktok.com/@login/video/1", False),
        ("", False),
    ],
)
def test_login_pages_are_recognised(url: str, expected: bool) -> None:
    assert is_login_page(url) is expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://www.instagram.com/reel/Cabc123/?igsh=MTIzNDU2&utm_source=qr#x",
            "https://www.instagram.com/reel/Cabc123/",
        ),
        (
            "https://www.tiktok.com/@koch/video/1?_t=8abc&_r=1&is_from_webapp=1",
            "https://www.tiktok.com/@koch/video/1",
        ),
        (
            "https://x.com/koch/status/1?s=20&t=tracking",
            "https://x.com/koch/status/1",
        ),
        (
            "http://twitter.com/koch/status/1",
            "https://twitter.com/koch/status/1",
        ),
        ("tiktok.com/@koch/video/1", "https://tiktok.com/@koch/video/1"),
        (
            "https://www.facebook.com/watch/?v=123456&mibextid=abc&fbclid=x",
            "https://www.facebook.com/watch/?v=123456",
        ),
        (
            "https://www.facebook.com/permalink.php?story_fbid=9&id=8&ref=share",
            "https://www.facebook.com/permalink.php?story_fbid=9&id=8",
        ),
        (
            "https://www.facebook.com/koch/videos/123456/?idorvanity=1",
            "https://www.facebook.com/koch/videos/123456/",
        ),
    ],
)
def test_the_address_of_a_post_loses_its_tracking(url: str, expected: str) -> None:
    assert clean_post_url(url) == expected


def test_a_post_address_that_is_too_long_is_not_kept() -> None:
    assert clean_post_url("https://x.com/koch/status/" + "1" * MAX_SOURCE) == ""
    assert clean_post_url("not a link") == ""
    assert clean_post_url("https://x.com/koch/status/1 and more") == ""


def query(address: str | None) -> dict[str, list[str]]:
    assert address is not None
    return parse_qs(urlsplit(address).query)


@pytest.mark.parametrize(
    ("url", "host", "path"),
    [
        ("https://www.tiktok.com/@koch/video/1", "www.tiktok.com", "/oembed"),
        ("https://vm.tiktok.com/ZMabc/", "www.tiktok.com", "/oembed"),
        ("https://x.com/koch/status/1", "publish.x.com", "/oembed"),
        ("https://twitter.com/koch/status/1", "publish.x.com", "/oembed"),
        (
            "https://www.instagram.com/reel/Cabc/",
            "graph.facebook.com",
            "/v25.0/instagram_oembed",
        ),
        (
            "https://www.facebook.com/koch/posts/123",
            "graph.facebook.com",
            "/v25.0/oembed_post",
        ),
        (
            "https://www.facebook.com/koch/videos/123",
            "graph.facebook.com",
            "/v25.0/oembed_video",
        ),
        (
            "https://www.facebook.com/reel/123",
            "graph.facebook.com",
            "/v25.0/oembed_video",
        ),
        (
            "https://www.facebook.com/watch/?v=123",
            "graph.facebook.com",
            "/v25.0/oembed_video",
        ),
        ("https://fb.watch/abc/", "graph.facebook.com", "/v25.0/oembed_video"),
    ],
)
def test_the_embed_interface_of_each_platform(url: str, host: str, path: str) -> None:
    endpoint = oembed_url(url)

    assert endpoint is not None
    parts = urlsplit(endpoint)
    assert (parts.scheme, parts.hostname, parts.path) == ("https", host, path)


def test_the_post_is_handed_over_cleaned_and_encoded() -> None:
    endpoint = oembed_url(
        "https://www.instagram.com/reel/Cabc/?igsh=secret&x=1 evil&url=https://evil"
    )

    # One parameter, only the clean address; tracking did not become a parameter.
    assert query(endpoint) == {
        "omitscript": ["true"],
        "url": ["https://www.instagram.com/reel/Cabc/"],
    }
    assert "secret" not in (endpoint or "")


def test_a_facebook_watch_address_keeps_the_video_in_the_parameter() -> None:
    endpoint = oembed_url("https://www.facebook.com/watch/?v=123456&fbclid=x")

    assert query(endpoint)["url"] == ["https://www.facebook.com/watch/?v=123456"]


@pytest.mark.parametrize(
    "url",
    [
        "https://www.threads.net/@koch/post/Cabc",
        "https://www.pinterest.com/pin/1/",
        "https://recipes.example/pasta",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "",
    ],
)
def test_other_links_have_no_embed_interface(url: str) -> None:
    assert oembed_url(url) is None


def test_the_embed_interface_is_only_ever_a_fixed_host() -> None:
    # Whatever is typed in, the request goes to the platform, not to the host
    # of the typed address.
    for url in (
        "https://www.tiktok.com@evil.example/x",
        "https://evil.example/https://www.tiktok.com/x",
        "https://www.tiktok.com.evil.example/x",
    ):
        endpoint = oembed_url(url)
        assert endpoint is None or urlsplit(endpoint).hostname in {
            "www.tiktok.com",
            "publish.x.com",
            "graph.facebook.com",
        }


# -- the text of a post, from an oEmbed answer

TIKTOK = {
    "version": "1.0",
    "type": "video",
    "title": CAPTION,
    "author_url": "https://www.tiktok.com/@koch",
    "author_name": "koch",
    "html": (
        '<blockquote class="tiktok-embed" cite="https://www.tiktok.com/@koch/video/1"'
        ' data-video-id="1" style="max-width: 605px;"> <section>'
        ' <a target="_blank" title="@koch" href="https://www.tiktok.com/@koch">@koch</a>'
        f" <p>{CAPTION}</p>"
        ' <a target="_blank" title="♬ Originalton - koch" href="https://x">'
        "♬ Originalton - koch</a> </section> </blockquote> "
        '<script async src="https://www.tiktok.com/embed.js"></script>'
    ),
    "thumbnail_url": "https://p16.example/thumb.jpeg",
    "provider_name": "TikTok",
}
X = {
    "url": "https://twitter.com/koch/status/1",
    "author_name": "Koch",
    "html": (
        '<blockquote class="twitter-tweet"><p lang="de" dir="ltr">Pasta: 200 g Nudeln,'
        ' 1 Dose Tomaten, Salz. Alles 15 Minuten kochen. <a href="https://t.co/x">'
        'pic.twitter.com/x</a></p>&mdash; Koch (@koch) <a href="https://twitter.com'
        '/koch/status/1">May 1, 2025</a></blockquote>\n'
    ),
    "type": "rich",
    "version": "1.0",
}
INSTAGRAM = {
    "version": "1.0",
    "author_name": "koch",
    "provider_name": "Instagram",
    "type": "rich",
    "width": 658,
    "html": (
        '<blockquote class="instagram-media" data-instgrm-captioned '
        'style="background:#FFF;"><div style="padding:16px;">'
        '<a href="https://www.instagram.com/reel/Cabc/" target="_blank">'
        '<div style="display: flex;"></div></a>'
        '<p style="margin:8px 0;"><a href="https://www.instagram.com/reel/Cabc/" '
        f'target="_blank">{CAPTION}</a></p>'
        '<p style="color:#c9c8cd;">A post shared by Koch (@koch)</p></div></blockquote>'
        '<script async src="//www.instagram.com/embed.js"></script>'
    ),
}


def test_the_caption_is_the_title_for_tiktok() -> None:
    text, thumbnail = oembed_text(json.dumps(TIKTOK))

    assert text == CAPTION
    assert thumbnail == "https://p16.example/thumb.jpeg"


def test_a_short_title_is_replaced_by_the_text_of_the_markup() -> None:
    short = {**TIKTOK, "title": "Pasta"}

    text, _ = oembed_text(json.dumps(short))

    assert CAPTION in text
    assert "<" not in text and "embed.js" not in text


def test_the_text_of_a_tweet_is_read_from_its_markup() -> None:
    text, thumbnail = oembed_text(json.dumps(X))

    assert "Pasta: 200 g Nudeln, 1 Dose Tomaten, Salz." in text
    assert "<" not in text and "widgets.js" not in text
    assert thumbnail == ""


def test_the_caption_of_an_instagram_post_is_read_from_its_markup() -> None:
    text, thumbnail = oembed_text(json.dumps(INSTAGRAM))

    assert CAPTION in text
    assert "style=" not in text and "embed.js" not in text
    assert thumbnail == ""


def test_the_answer_can_be_bytes() -> None:
    assert oembed_text(json.dumps(TIKTOK).encode())[0] == CAPTION


@pytest.mark.parametrize(
    "body",
    ["", "not json", "[]", '"text"', "123", "null", "{", '{"html": 5, "title": []}'],
)
def test_an_answer_without_text_gives_nothing(body: str) -> None:
    assert oembed_text(body) == ("", "")


@pytest.mark.parametrize(
    "thumbnail",
    [
        "javascript:alert(1)",
        "data:image/png;base64,AAAA",
        "//cdn.example/thumb.jpg",
        "/thumb.jpg",
        "",
        None,
        5,
        ["https://p16.example/thumb.jpeg"],
        "https://p16.example/" + "a" * MAX_SOURCE,
    ],
)
def test_only_a_web_address_is_taken_as_the_thumbnail(thumbnail: Any) -> None:
    _, found = oembed_text(json.dumps({**TIKTOK, "thumbnail_url": thumbnail}))

    assert found == ""


def test_a_huge_markup_is_limited() -> None:
    huge = {"html": "".join(f"<p>line {i:07d}</p>" for i in range(100000))}

    text, _ = oembed_text(json.dumps(huge))

    assert 0 < len(text) <= 30000


def test_a_huge_caption_is_limited() -> None:
    text, _ = oembed_text(json.dumps({**TIKTOK, "title": "200 g Nudeln. " * 100000}))

    assert 0 < len(text) <= 30000


def test_the_text_is_enough_for_a_recipe_from_this_length_on() -> None:
    assert len(CAPTION) >= MIN_POST_TEXT


# -- the preview text of a page


def head(*tags: str) -> str:
    return f"<html><head><title>t</title>{''.join(tags)}</head><body></body></html>"


def meta(key: str, content: str, attribute: str = "property") -> str:
    return f'<meta {attribute}="{key}" content="{content}">'


def test_the_preview_text_is_title_and_description() -> None:
    page = head(
        meta("og:title", "Pasta von Koch"),
        meta("og:description", "200 g Nudeln &amp; 1 Dose Tomaten"),
    )

    assert page_meta_text(page) == "Pasta von Koch\n200 g Nudeln & 1 Dose Tomaten"


def test_the_first_description_that_exists_is_taken() -> None:
    page = head(
        meta("description", "plain"),
        meta("twitter:description", "twitter", "name"),
    )

    assert page_meta_text(page) == "twitter"


def test_a_description_that_repeats_the_title_is_not_doubled() -> None:
    page = head(meta("og:title", "Pasta"), meta("og:description", "Pasta"))

    assert page_meta_text(page) == "Pasta"


def test_markup_in_the_preview_text_is_made_harmless() -> None:
    page = head(meta("og:description", "&lt;b&gt;200 g&lt;/b&gt; Mehl&lt;br&gt;2 Eier"))

    text = page_meta_text(page)

    assert "200 g" in text and "2 Eier" in text
    assert "<" not in text and ">" not in text


@pytest.mark.parametrize(
    "page",
    [
        "",
        "<html></html>",
        head(),
        head(meta("og:image", "https://x/y.jpg")),
        head(meta("og:description", "   ")),
    ],
)
def test_a_page_without_preview_text_gives_nothing(page: str) -> None:
    assert page_meta_text(page) == ""


# -- describing an answer for the log


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("<html>blocked</html>", "not JSON, 20 characters"),
        (b"", "not JSON, 0 characters"),
        ("[1, 2]", "JSON, but not an object"),
        ("{}", "fields: no fields"),
        ('{"title": "x", "html": "y"}', "fields: html, title"),
        (
            '{"message": "Something  went\\nwrong", "code": 1}',
            "fields: code, message; message: Something went wrong",
        ),
        ('{"error": 5}', "fields: error"),
    ],
)
def test_an_answer_is_described_without_its_content(body, expected: str) -> None:
    assert describe_answer(body) == expected


def test_the_description_of_an_answer_is_short() -> None:
    data = {f"field{i}": "x" for i in range(100)}
    data["message"] = "m" * 1000

    assert len(describe_answer(json.dumps(data))) < 400


# -- which address names a post


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.tiktok.com/@koch/video/7000000000000000001", True),
        ("https://www.tiktok.com/@/video/7000000000000000001?_r=1&_t=8abc", True),
        ("https://www.tiktok.com/@koch/photo/7000000000000000001", True),
        ("https://www.instagram.com/reel/Cabc123/", True),
        ("https://www.facebook.com/reel/123456789", True),
        ("https://www.facebook.com/watch/?v=123456", True),
        ("https://x.com/koch/status/1234567890", True),
        ("https://www.tiktok.com/?_r=1", False),
        ("https://www.tiktok.com", False),
        ("https://www.tiktok.com/login?redirect_url=x", False),
        ("https://www.instagram.com/accounts/login/?next=%2Fp%2Fabc%2F", False),
        ("https://vm.tiktok.com/ZMabc123/", False),
        ("https://www.tiktok.com/t/ZTabc123/", False),
        ("https://www.facebook.com/share/v/abc123/", False),
        ("https://fb.watch/abc123/", False),
        ("https://recipes.example/@koch/video/1", False),
        ("not a link", False),
        ("", False),
    ],
)
def test_the_address_of_a_post_is_told_from_the_rest(url: str, expected: bool) -> None:
    assert is_post_address(url) is expected
