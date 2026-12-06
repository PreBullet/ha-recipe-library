"""Serialize schemas the way the running Home Assistant does.

Home Assistant 2026.10 and newer serialize forms and structures with
``probatio``, older versions with ``voluptuous-serialize`` and
``voluptuous-openapi``. The tests use these helpers, so they run with both.
"""

from typing import Any

from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import llm

try:
    import probatio
except ImportError:  # Home Assistant before 2026.10
    probatio = None
    import voluptuous_openapi
    import voluptuous_serialize


def form_fields(schema: Any) -> list[dict[str, Any]]:
    """Return the fields of a form as the frontend gets them."""
    if probatio is not None:
        return probatio.to_field_list(schema, custom_serializer=cv.custom_serializer)
    return voluptuous_serialize.convert(schema, custom_serializer=cv.custom_serializer)


def openapi(schema: Any) -> dict[str, Any]:
    """Return a structure as the AI providers get it (JSON schema)."""
    if probatio is not None:
        return probatio.to_openapi(schema, custom_serializer=llm.selector_serializer)
    return voluptuous_openapi.convert(schema, custom_serializer=llm.selector_serializer)
