"""A stand-in for the Gemini API: a local server that answers the way Google does.

No real key and no real address is used anywhere in the tests. The code under
test is pointed at this server by replacing the address template of
``ai_video`` (a test checks the real template separately).
"""

from __future__ import annotations

import json
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from aiohttp import web
from aiohttp.test_utils import TestServer

# Looks like a key but is made up, and must never show up anywhere.
TEST_KEY = "AIzaSyTEST-NOT-A-REAL-KEY-0123456789"
OTHER_KEY = "AIzaSyOTHER-NOT-A-REAL-KEY-9876543210"

RECIPE_ANSWER = {
    "title": "Tomato pasta",
    "ingredients": ["200 g pasta", "1 can tomatoes"],
    "steps": ["Boil the pasta.", "Add the sauce."],
    "time": "30 min",
    "servings": "4",
    "notes": "Watched by the fake Gemini.",
}


def reply(text: str | dict | None = None, **candidate: Any) -> dict[str, Any]:
    """Return the body of a successful answer with ``text`` as the answer."""
    if text is None:
        text = RECIPE_ANSWER
    if isinstance(text, dict):
        text = json.dumps(text)
    return {
        "candidates": [
            {
                "content": {"role": "model", "parts": [{"text": text}]},
                "finishReason": "STOP",
                **candidate,
            }
        ],
        "usageMetadata": {"totalTokenCount": 123},
    }


def failure(status: str, code: int, reason: str | None = None) -> dict[str, Any]:
    """Return the body of an error of Google, with a message that must not leak."""
    error: dict[str, Any] = {
        "code": code,
        "message": f"secret detail of Google about {TEST_KEY}",
        "status": status,
    }
    if reason:
        error["details"] = [
            {"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": reason}
        ]
    return {"error": error}


@dataclass
class Answer:
    """What the server does with one request."""

    status: int = 200
    body: Any = field(default_factory=reply)  # JSON, or bytes as they are
    headers: dict[str, str] = field(default_factory=dict)
    wait: Callable[[], Awaitable[Any]] | None = None
    chunks: int = 0  # more than 0: send the body in this many chunks, no length


@dataclass
class Seen:
    """One request that arrived."""

    path: str
    headers: dict[str, str]
    query: str
    raw: bytes

    @property
    def json(self) -> Any:
        return json.loads(self.raw)


class FakeGoogle:
    """The server. ``requests`` is what arrived, ``answers`` what is sent next."""

    def __init__(self) -> None:
        self.requests: list[Seen] = []
        self.answers: deque[Answer] = deque()
        self.default = Answer()
        self.server: TestServer | None = None

    @property
    def template(self) -> str:
        """The address template that replaces the one of Google."""
        assert self.server is not None
        port = self.server.port
        return f"http://127.0.0.1:{port}/v1beta/models/{{model}}:generateContent"

    def queue(self, *answers: Answer) -> None:
        """Answer the next requests with these, one each, then as before."""
        self.answers.extend(answers)

    async def start(self) -> FakeGoogle:
        app = web.Application()
        app.router.add_route("*", "/{tail:.*}", self._handle)
        self.server = TestServer(app)
        await self.server.start_server()
        return self

    async def close(self) -> None:
        if self.server is not None:
            await self.server.close()

    async def _handle(self, request: web.Request) -> web.StreamResponse:
        raw = await request.read()
        self.requests.append(
            Seen(request.path_qs, dict(request.headers), request.query_string, raw)
        )
        answer = self.answers.popleft() if self.answers else self.default
        if answer.wait is not None:
            await answer.wait()
        body = answer.body
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        headers = {"Content-Type": "application/json", **answer.headers}
        if not answer.chunks:
            return web.Response(status=answer.status, body=body, headers=headers)
        response = web.StreamResponse(status=answer.status, headers=headers)
        await response.prepare(request)
        size = max(1, len(body) // answer.chunks)
        for start in range(0, len(body), size):
            await response.write(body[start : start + size])
        await response.write_eof()
        return response
