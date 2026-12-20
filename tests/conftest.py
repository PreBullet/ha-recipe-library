"""Shared test fixtures."""

import asyncio
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from homeassistant.core import HomeAssistant

from custom_components.recipe_library import ai_video
from custom_components.recipe_library import fetch as fetch_module
from custom_components.recipe_library.fetch import SafeResolver

from .google_fake import FakeGoogle
from .ha_testing import PLUGIN, get_test_config_dir

pytest_plugins = PLUGIN


def _files_in(folder: Path) -> dict[Path, tuple[int, int]]:
    """Return every file below a folder with its size and time of change."""
    return {
        path: (stat.st_size, stat.st_mtime_ns)
        for path in folder.rglob("*")
        if path.is_file() and (stat := path.stat())
    }


@pytest.fixture(scope="session", autouse=True)
def leave_no_files_behind() -> Iterator[None]:
    """Fail the run when a test writes into the folder of the test package.

    The package keeps one configuration folder for all tests, inside the package
    or inside this project, depending on its version. Tests must use their own.
    """
    shared = Path(get_test_config_dir())
    before = _files_in(shared)
    yield
    left = sorted(str(path) for path in _files_in(shared).keys() - before.keys())
    changed = sorted(
        str(path)
        for path, state in _files_in(shared).items()
        if path in before and before[path] != state
    )
    assert not left and not changed, (
        f"Tests left files in {shared}: new {left[:5]}, changed {changed[:5]}"
    )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Allow Home Assistant to load the integration from custom_components."""
    return


@pytest.fixture
async def hass(hass: HomeAssistant, tmp_path: Path) -> HomeAssistant:
    """Give every test its own configuration folder, so nothing is left behind."""
    hass.config.config_dir = str(tmp_path)
    return hass


@pytest.fixture
def image_dir(hass: HomeAssistant, tmp_path: Path) -> Path:
    """Keep photo files of a test in a temporary configuration folder."""
    hass.config.config_dir = str(tmp_path)
    return tmp_path / ".storage" / "recipe_library_images"


class Site:
    """A local web server that records the requests it gets."""

    def __init__(self, server: TestServer) -> None:
        self.server = server
        self.requests: list[web.Request] = []

    def url(self, path: str = "/", host: str = "127.0.0.1") -> str:
        return f"http://{host}:{self.server.port}{path}"


@pytest.fixture
async def make_site(
    monkeypatch: pytest.MonkeyPatch, socket_enabled: None
) -> AsyncIterator[Callable[..., Any]]:
    """Start a local server; its address is let through like a public one."""
    servers: list[TestServer] = []

    async def start(routes: dict[str, Callable[..., Any]]) -> Site:
        site: Site

        def wrap(handler: Callable[..., Any]) -> Callable[..., Any]:
            async def run(request: web.Request) -> web.StreamResponse:
                site.requests.append(request)
                return await handler(request)

            return run

        app = web.Application()
        for path, handler in routes.items():
            app.router.add_get(path, wrap(handler))
        server = TestServer(app)
        await server.start_server()
        servers.append(server)
        site = Site(server)
        monkeypatch.setattr(fetch_module, "ALLOWED_PORTS", (80, 443, server.port))
        original = fetch_module.is_public_address
        monkeypatch.setattr(
            fetch_module, "is_public_address", lambda a: a == "127.0.0.1" or original(a)
        )
        return site

    yield start
    for server in servers:
        await server.close()


@pytest.fixture
async def google(
    monkeypatch: pytest.MonkeyPatch, socket_enabled: None
) -> AsyncIterator[FakeGoogle]:
    """A simulated Gemini API; the integration talks to it instead of Google."""
    fake = await FakeGoogle().start()
    monkeypatch.setattr(ai_video, "GEMINI_URL", fake.template)
    monkeypatch.setattr(ai_video, "RETRY_DELAY", 0)
    yield fake
    await fake.close()


@dataclass
class Attempts:
    """What was tried on the network during a test."""

    resolved: list[str] = field(default_factory=list)  # host names looked up
    connected: list[Any] = field(default_factory=list)  # addresses connected to

    def reset(self) -> None:
        """Forget what happened so far, e.g. while the test client was set up."""
        self.resolved.clear()
        self.connected.clear()


@pytest.fixture
def attempts(monkeypatch: pytest.MonkeyPatch) -> Attempts:
    """Record every name lookup and every connection that is opened.

    Both are passed on unchanged, so a test with a local server still works.
    Tests use it to show that an address that is refused is never looked up
    and never connected to, not merely that the error came out right.
    """
    seen = Attempts()
    loop_type = asyncio.selector_events.BaseSelectorEventLoop
    sock_connect = loop_type.sock_connect
    resolve = SafeResolver.resolve

    async def spy_connect(self: Any, sock: Any, address: Any) -> None:
        seen.connected.append(address)
        return await sock_connect(self, sock, address)

    async def spy_resolve(self: SafeResolver, host: str, *args: Any, **kwargs: Any):
        seen.resolved.append(host)
        return await resolve(self, host, *args, **kwargs)

    monkeypatch.setattr(loop_type, "sock_connect", spy_connect)
    monkeypatch.setattr(SafeResolver, "resolve", spy_resolve)
    return seen
