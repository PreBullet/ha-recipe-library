"""Languages of recipes: telling them apart and naming them.

Pure Python without Home Assistant imports. A language is handled as its
primary code in lower case (``de``, ``en``), so ``de-DE`` and ``de_AT`` are
both ``de``. Whether a recipe has to be translated is decided by comparing
these codes.
"""

from __future__ import annotations

import re
from typing import Any

# English names of the languages a recipe is likely to be in. They tell an AI
# which language to translate into; a code that is not listed is passed as it
# is, which the AI understands as well.
LANGUAGE_NAMES: dict[str, str] = {
    "ar": "Arabic",
    "bg": "Bulgarian",
    "ca": "Catalan",
    "cs": "Czech",
    "da": "Danish",
    "de": "German",
    "el": "Greek",
    "en": "English",
    "es": "Spanish",
    "et": "Estonian",
    "fi": "Finnish",
    "fr": "French",
    "he": "Hebrew",
    "hi": "Hindi",
    "hr": "Croatian",
    "hu": "Hungarian",
    "id": "Indonesian",
    "is": "Icelandic",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "lt": "Lithuanian",
    "lv": "Latvian",
    "nl": "Dutch",
    "no": "Norwegian",
    "pl": "Polish",
    "pt": "Portuguese",
    "ro": "Romanian",
    "ru": "Russian",
    "sk": "Slovak",
    "sl": "Slovenian",
    "sr": "Serbian",
    "sv": "Swedish",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "vi": "Vietnamese",
    "zh": "Chinese",
}

# Codes that mean the same language as another one.
_SAME_LANGUAGE = {"nb": "no", "nn": "no", "iw": "he", "in": "id"}
# Three-letter codes (ISO 639-2) that an AI sometimes answers with.
_THREE_LETTER = {
    "ara": "ar", "bul": "bg", "cat": "ca", "ces": "cs", "cze": "cs", "dan": "da",
    "deu": "de", "ger": "de", "ell": "el", "gre": "el", "eng": "en", "spa": "es",
    "est": "et", "fin": "fi", "fra": "fr", "fre": "fr", "heb": "he", "hin": "hi",
    "hrv": "hr", "hun": "hu", "ind": "id", "isl": "is", "ice": "is", "ita": "it",
    "jpn": "ja", "kor": "ko", "lit": "lt", "lav": "lv", "nld": "nl", "dut": "nl",
    "nor": "no", "pol": "pl", "por": "pt", "ron": "ro", "rum": "ro", "rus": "ru",
    "slk": "sk", "slo": "sk", "slv": "sl", "srp": "sr", "swe": "sv", "tha": "th",
    "tur": "tr", "ukr": "uk", "vie": "vi", "zho": "zh", "chi": "zh",
}  # fmt: skip
# How a language calls itself, as far as an AI is likely to answer with it.
_NATIVE_NAMES = {
    "deutsch": "de",
    "español": "es",
    "espanol": "es",
    "français": "fr",
    "francais": "fr",
    "italiano": "it",
    "nederlands": "nl",
    "português": "pt",
    "portugues": "pt",
    "svenska": "sv",
    "dansk": "da",
    "norsk": "no",
    "polski": "pl",
    "čeština": "cs",
    "türkçe": "tr",
    "русский": "ru",
}
_BY_NAME = {name.lower(): code for code, name in LANGUAGE_NAMES.items()} | _NATIVE_NAMES
# Codes that say "no language" or "several".
_NOT_A_LANGUAGE = frozenset({"und", "zxx", "mul", "mis"})
_CODE_RE = re.compile(r"^[a-z]{2,3}$")
_MAX_LENGTH = 40  # longer values are no language tag


def normalize(value: Any) -> str:
    """Return the primary language code of a tag or a name, or ``""``.

    Accepts tags such as ``de``, ``de-DE``, ``pt_BR`` and ``zh-Hans``, the
    English names of languages and a few native names. Anything else, also
    "unknown" and an empty value, gives ``""``.
    """
    if not isinstance(value, str):
        return ""
    text = value.strip().lower().replace("_", "-")
    if not text or len(text) > _MAX_LENGTH:
        return ""
    if text in _BY_NAME:
        return _BY_NAME[text]
    code = text.split("-", 1)[0]
    code = _SAME_LANGUAGE.get(code) or _THREE_LETTER.get(code) or code
    if not _CODE_RE.match(code) or code in _NOT_A_LANGUAGE:
        return ""
    return code


def same(first: Any, second: Any) -> bool:
    """Whether two languages are the same one (both have to be known)."""
    first, second = normalize(first), normalize(second)
    return bool(first) and first == second


def name_for_ai(code: str) -> str:
    """Return how to name a language to an AI: its English name and its code."""
    code = normalize(code)
    if not code:
        raise ValueError("not a language")
    name = LANGUAGE_NAMES.get(code)
    return f"{name} (language code '{code}')" if name else f"the language '{code}'"
