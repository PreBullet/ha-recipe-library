"""Tests for telling languages apart (codes, names, comparing)."""

import pytest

from custom_components.recipe_library.language import (
    LANGUAGE_NAMES,
    name_for_ai,
    normalize,
    same,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("de", "de"),
        ("DE", "de"),
        (" en ", "en"),
        ("de-DE", "de"),
        ("de_AT", "de"),
        ("pt-BR", "pt"),
        ("zh-Hans", "zh"),
        ("nb", "no"),  # Norwegian has two written forms
        ("nn-NO", "no"),
        ("iw", "he"),
        ("eng", "en"),
        ("deu", "de"),
        ("ger", "de"),
        ("English", "en"),
        ("german", "de"),
        ("Deutsch", "de"),
        ("Français", "fr"),
        ("fil", "fil"),  # a three-letter code without a two-letter one stays
    ],
)
def test_a_language_is_its_primary_code(value: str, expected: str) -> None:
    assert normalize(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        None,
        5,
        ["de"],
        {"name": "de"},
        "unknown",
        "und",
        "mul",
        "x",
        "d3",
        "de!",
        "a" * 80,
        "Klingon speaking people of the north",
    ],
)
def test_anything_else_is_no_language(value: object) -> None:
    assert normalize(value) == ""


def test_the_same_language_in_different_spellings_is_the_same() -> None:
    assert same("de", "de-AT")
    assert same("pt_BR", "pt")
    assert same("nb", "nn")
    assert same("German", "de")


def test_languages_that_differ_or_are_unknown_are_not_the_same() -> None:
    assert not same("de", "en")
    assert not same("", "")  # unknown is not the same as unknown
    assert not same("de", "")
    assert not same(None, "de")


def test_all_listed_names_are_known_codes() -> None:
    for code, name in LANGUAGE_NAMES.items():
        assert normalize(code) == code
        assert normalize(name) == code


def test_a_language_is_named_for_the_ai_with_its_code() -> None:
    assert name_for_ai("de") == "German (language code 'de')"
    assert name_for_ai("pt-BR") == "Portuguese (language code 'pt')"
    assert name_for_ai("fil") == "the language 'fil'"


def test_a_value_that_is_no_language_cannot_be_named() -> None:
    with pytest.raises(ValueError):
        name_for_ai("nonsense!")
