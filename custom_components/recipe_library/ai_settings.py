"""Which AI Task entity runs which import job, and the Gemini settings.

Pure Python without Home Assistant imports. The choice is made in the options
of the integration (Settings > Devices & services > Recipe Library > Configure).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .const import (
    AI_JOBS,
    CONF_GEMINI_API_KEY,
    CONF_GEMINI_MODEL,
    DEFAULT_GEMINI_MODEL,
    GEMINI_MODELS,
)

# Printable ASCII without spaces. Google does not document the format of its
# keys, so only what could do harm in a header is refused.
_API_KEY_RE = re.compile(r"[\x21-\x7e]{10,256}\Z")


def entity_for_job(options: Mapping[str, Any], job: str) -> str | None:
    """Return the AI Task entity chosen for ``job``.

    ``None`` means nothing was chosen: the import then passes no entity to
    Home Assistant, which uses its preferred AI Task entity.
    """
    if job not in AI_JOBS:
        raise ValueError(f"unknown AI job: {job}")
    value = options.get(job)
    return value if isinstance(value, str) and value else None


def valid_api_key(value: Any) -> bool:
    """Whether ``value`` can be a Gemini API key (it is not checked with Google)."""
    return isinstance(value, str) and _API_KEY_RE.match(value) is not None


def gemini_api_key(options: Mapping[str, Any]) -> str | None:
    """Return the saved Gemini API key, or ``None`` if there is no usable one."""
    value = options.get(CONF_GEMINI_API_KEY)
    return value if valid_api_key(value) else None


def gemini_model(options: Mapping[str, Any]) -> str:
    """Return the chosen Gemini model, or the default if there is no valid choice."""
    value = options.get(CONF_GEMINI_MODEL)
    return value if value in GEMINI_MODELS else DEFAULT_GEMINI_MODEL
