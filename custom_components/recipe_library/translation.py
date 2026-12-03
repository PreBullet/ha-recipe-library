"""The preferred language and the offer to translate an imported recipe.

The preferred language is chosen in the options of the integration. Without a
choice it is the language of Home Assistant. A draft whose language is known
and differs from it gets an offer: the card asks whether to translate, and
only if the user agrees an AI does it (see ``ai_import.async_translate``).
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .ai_import import _options, ai_available
from .const import CONF_LANGUAGE
from .language import normalize, same


def preferred_language(hass: HomeAssistant) -> str:
    """Return the preferred language as a code, for example ``de``.

    That is the language chosen in the options, else the one of Home Assistant.
    """
    return (
        normalize(_options(hass).get(CONF_LANGUAGE))
        or normalize(hass.config.language)
        or "en"
    )


def with_offer(hass: HomeAssistant, draft: dict[str, Any]) -> dict[str, Any]:
    """Add ``translate`` to a draft if the recipe should be offered for translation.

    ``translate`` is ``{"from": <code>, "to": <code>}``. It is only there if
    the language of the draft is known, differs from the preferred language
    and an AI could do the translation: a draft that an AI has read shows that
    there is one, for the others it is looked at. Nothing is translated here.
    """
    language = draft.get("language", "")
    target = preferred_language(hass)
    if (
        language
        and not same(language, target)
        and (draft.get("ai") or ai_available(hass))
    ):
        draft["translate"] = {"from": normalize(language), "to": target}
    return draft
