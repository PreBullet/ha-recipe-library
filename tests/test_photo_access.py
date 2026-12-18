"""Tests for the access to photos: a login or a signed address is needed."""

from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.auth.const import GROUP_ID_USER
from homeassistant.components import media_source
from homeassistant.components.http.auth import async_sign_path
from homeassistant.components.media_player import async_process_play_media_url
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.recipe_library.const import (
    DOMAIN,
    IMAGE_SIGN_VALID,
    MAX_SIGN_IMAGES,
)
from custom_components.recipe_library.storage import async_get_store

from .test_integration import JPEG, PNG, call, setup_integration, signed_path, upload

NO_SUCH_PHOTO = "0" * 32 + ".jpg"


def change_signature(path: str) -> str:
    """Return the address with the first character of the signature changed.

    Not the last one: its lowest bits are padding, a change there can leave the
    decoded signature as it was.
    """
    head, dot, signature = path.rpartition(".")
    return f"{head}{dot}{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"


# -- without a login


async def test_a_photo_cannot_be_opened_without_a_login(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, image_dir: Path
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)
    http = await hass_client_no_auth()

    response = await http.get(f"/api/recipe_library/image/{name}")

    assert response.status == 401
    assert JPEG not in await response.read()


async def test_a_photo_can_be_opened_with_the_login_header(
    hass: HomeAssistant, hass_ws_client, hass_client, image_dir: Path
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)

    response = await (await hass_client()).get(f"/api/recipe_library/image/{name}")

    assert response.status == 200
    assert await response.read() == JPEG


# -- the command that signs addresses


async def test_signed_addresses_are_given_for_a_whole_list(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    first, second = await upload(client), await upload(client, PNG)

    response = await call(client, "image/sign", images=[first, second, first])

    assert response["success"]
    assert response["result"]["expires_in"] == IMAGE_SIGN_VALID == 3600
    signed = response["result"]["images"]
    assert list(signed) == [first, second]  # every name once
    for name, path in signed.items():
        parts = urlsplit(path)
        assert parts.path == f"/api/recipe_library/image/{name}"
        assert [key for key, _ in parse_qsl(parts.query)] == ["authSig"]
        assert not path.startswith("http")  # a path: the card adds the base address


async def test_a_signed_address_opens_its_photo_for_a_normal_user(
    hass: HomeAssistant,
    hass_ws_client,
    hass_client_no_auth,
    hass_read_only_access_token: str,
    image_dir: Path,
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    name = await upload(client)
    http = await hass_client_no_auth()

    response = await http.get(await signed_path(client, name))

    assert response.status == 200
    assert await response.read() == JPEG


async def test_a_signed_address_is_valid_for_an_hour(
    hass: HomeAssistant,
    hass_ws_client,
    hass_client_no_auth,
    freezer: FrozenDateTimeFactory,
    image_dir: Path,
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)
    path = await signed_path(client, name)
    http = await hass_client_no_auth()

    freezer.tick(timedelta(seconds=IMAGE_SIGN_VALID - 30))
    assert (await http.get(path)).status == 200

    freezer.tick(timedelta(seconds=60))
    assert (await http.get(path)).status == 401


async def test_a_changed_signature_is_refused(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, image_dir: Path
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)
    path = await signed_path(client, name)
    http = await hass_client_no_auth()

    assert (await http.get(change_signature(path))).status == 401
    assert (await http.get(path.split("?")[0])).status == 401
    assert (await http.get(path + "&extra=1")).status == 401


async def test_a_signature_only_opens_the_photo_it_was_made_for(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, image_dir: Path
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    first, second = await upload(client), await upload(client, PNG)
    path = await signed_path(client, first)
    http = await hass_client_no_auth()

    other = path.replace(first, second)

    assert (await http.get(other)).status == 401
    assert (await http.get(path)).status == 200


async def test_a_signature_does_not_open_a_photo_with_another_name(
    hass: HomeAssistant, hass_client_no_auth, image_dir: Path
) -> None:
    """Even a valid signature does not make a bad name work: the view checks too."""
    await setup_integration(hass)
    http = await hass_client_no_auth()
    lifetime = timedelta(hours=1)

    for name in (
        "abc.jpg",
        "0" * 32 + ".svg",
        "0" * 32 + ".jpg.txt",
        NO_SUCH_PHOTO,
    ):
        path = async_sign_path(hass, f"/api/recipe_library/image/{name}", lifetime)
        assert (await http.get(path)).status == 404

    for name in (
        "..%2F..%2Fsecrets.yaml",
        "%2e%2e%2f%2e%2e%2fconfiguration.yaml",
        "0" * 32 + ".jpg%0A",
    ):
        path = async_sign_path(hass, f"/api/recipe_library/image/{name}", lifetime)
        assert (await http.get(path)).status in (400, 401, 404)


async def test_a_signature_stops_working_when_the_login_is_revoked(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, image_dir: Path
) -> None:
    """After a logout the address no longer works, although it has not expired."""
    await setup_integration(hass)
    user = await hass.auth.async_create_user("Cook", group_ids=[GROUP_ID_USER])
    refresh_token = await hass.auth.async_create_refresh_token(
        user, "https://example.test/"
    )
    client = await hass_ws_client(
        hass, hass.auth.async_create_access_token(refresh_token)
    )
    name = await upload(client)
    path = await signed_path(client, name)
    http = await hass_client_no_auth()
    assert (await http.get(path)).status == 200
    # Close our side first. Home Assistant also hangs up this connection when the
    # token goes, and a newer aiohttp then leaves a heartbeat timer behind.
    await client.close()
    await hass.async_block_till_done()

    hass.auth.async_remove_refresh_token(refresh_token)

    assert (await http.get(path)).status == 401


async def test_a_signature_does_not_survive_a_restart(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, image_dir: Path
) -> None:
    """Home Assistant makes a new signing secret at every start."""
    from homeassistant.components.http.auth import DATA_SIGN_SECRET  # noqa: PLC0415

    await setup_integration(hass)
    client = await hass_ws_client(hass)
    name = await upload(client)
    path = await signed_path(client, name)
    http = await hass_client_no_auth()
    assert (await http.get(path)).status == 200

    del hass.data[DATA_SIGN_SECRET]

    assert (await http.get(path)).status == 401
    assert (await http.get(await signed_path(client, name))).status == 200


@pytest.mark.parametrize(
    "name",
    [
        "",
        "abc.jpg",
        "../" + NO_SUCH_PHOTO,
        "..%2F" + NO_SUCH_PHOTO,
        "x/" + NO_SUCH_PHOTO,
        NO_SUCH_PHOTO.upper(),
        "0" * 32 + ".svg",
        "0" * 32 + ".gif",
        "0" * 32 + ".jpg.txt",
        "0" * 32 + ".jpg\n",
        " " + NO_SUCH_PHOTO,
        "0" * 31 + ".jpg",
    ],
)
async def test_only_photo_names_are_signed(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, name: str
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    # One bad name refuses the whole list, nothing is signed.
    response = await call(client, "image/sign", images=[NO_SUCH_PHOTO, name])

    assert not response["success"]
    assert response["error"]["code"] == "invalid_format"


@pytest.mark.parametrize("images", [[], "nope", [1], None])
async def test_the_list_to_sign_must_be_a_list_of_names(
    hass: HomeAssistant, hass_ws_client, image_dir: Path, images: object
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)

    response = await call(client, "image/sign", images=images)

    assert response["error"]["code"] == "invalid_format"


async def test_a_list_that_is_too_long_is_refused(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    names = [f"{number:032x}.jpg" for number in range(MAX_SIGN_IMAGES + 1)]

    response = await call(client, "image/sign", images=names)
    assert response["error"]["code"] == "invalid_format"

    response = await call(client, "image/sign", images=names[:MAX_SIGN_IMAGES])
    assert response["success"]
    assert len(response["result"]["images"]) == MAX_SIGN_IMAGES


async def test_a_photo_that_does_not_exist_is_signed_but_not_served(
    hass: HomeAssistant, hass_ws_client, hass_client_no_auth, image_dir: Path
) -> None:
    """Signing only vouches for the address, the view still looks for the file."""
    await setup_integration(hass)
    client = await hass_ws_client(hass)
    http = await hass_client_no_auth()

    response = await http.get(await signed_path(client, NO_SUCH_PHOTO))

    assert response.status == 404


# Home Assistant hangs up on a client that sends a command before it logs in. A
# newer aiohttp then re-arms the heartbeat timer of that closed socket when the
# client's closing frame arrives, and the timer outlives the test.
@pytest.mark.parametrize("expected_lingering_timers", [True])
async def test_signing_needs_a_login(
    hass: HomeAssistant, hass_client_no_auth, image_dir: Path
) -> None:
    await setup_integration(hass)
    http = await hass_client_no_auth()
    socket = await http.ws_connect("/api/websocket")
    assert (await socket.receive_json())["type"] == "auth_required"

    await socket.send_json(
        {"id": 1, "type": f"{DOMAIN}/image/sign", "images": [NO_SUCH_PHOTO]}
    )

    answer = await socket.receive_json()
    assert answer["type"] == "auth_invalid"
    assert "authSig" not in str(answer)


async def test_signing_says_so_when_the_integration_is_not_running(
    hass: HomeAssistant, hass_ws_client, image_dir: Path
) -> None:
    entry = await setup_integration(hass)
    client = await hass_ws_client(hass)
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    response = await call(client, "image/sign", images=[NO_SUCH_PHOTO])

    assert response["error"]["code"] == "not_loaded"


# -- the media source


async def test_the_address_of_the_media_source_needs_a_login_too(
    hass: HomeAssistant, hass_client_no_auth, image_dir: Path
) -> None:
    """AI Task reads the file itself; players get a signed address from HA."""
    assert await async_setup_component(hass, "media_source", {})
    await setup_integration(hass)
    name = await hass.async_add_executor_job(
        async_get_store(hass).images.save, JPEG, "jpg"
    )
    media = await media_source.async_resolve_media(
        hass, f"media-source://{DOMAIN}/{name}", None
    )
    http = await hass_client_no_auth()

    assert (await http.get(media.url)).status == 401

    signed = async_process_play_media_url(hass, media.url, allow_relative_url=True)
    assert "authSig=" in signed
    response = await http.get(signed)
    assert response.status == 200
    assert await response.read() == JPEG
