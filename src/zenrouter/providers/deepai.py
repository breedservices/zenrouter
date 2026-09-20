"""DeepAI provider client over wreq. History, no token cap."""

from __future__ import annotations

import hashlib
import json
import random
import uuid
from collections.abc import AsyncGenerator, Mapping, Sequence
from typing import Any, Self

from wreq import Multipart, Part

from zenrouter.client import AsyncHttpClient

API_URL = "https://api.deepai.org/hacking_is_a_serious_crime"
DEFAULT_MODEL = "standard"
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
)


def generate_api_key(user_agent: str = USER_AGENT) -> str:
    """Port of g4f DeepAI tryit key generation."""
    rnd = str(round(random.random() * 100000000000))

    def _h(s: str) -> str:
        return hashlib.md5(s.encode()).hexdigest()[::-1]

    h1 = _h(user_agent + rnd + "hackers_become_a_little_stinkier_every_time_they_hack")
    h2 = _h(user_agent + h1)
    h3 = _h(user_agent + h2)
    return f"tryit-{rnd}-{h3}"


def resolve_model(model: str, models: Sequence[str]) -> str:
    """Unknown ids fall back to default."""
    return model if model in models else DEFAULT_MODEL


def build_multipart(messages: Sequence[Mapping[str, str]], model: str) -> Multipart:
    """Build DeepAI chat form fields."""
    fields = {
        "chat_style": "chat",
        "chatHistory": json.dumps([dict(m) for m in messages]),
        "model": model,
        "session_uuid": str(uuid.uuid4()),
        "sensitivity_request_id": str(uuid.uuid4()),
        "hacker_is_stinky": "very_stinky",
        "enabled_tools": json.dumps(["image_generator", "image_editor"], separators=(",", ":")),
    }
    return Multipart(*(Part(name=k, value=v) for k, v in fields.items()))


def parse_body(body: str) -> str:
    """First \\x1c segment is chat text; rest are tool JSON (sources/images)."""
    return body.split("\x1c")[0]


class DeepAI:
    """Async DeepAI chat client. Holds message history."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        messages: Sequence[Mapping[str, str]] | None = None,
        **client_kwargs: Any,
    ) -> None:
        self.model = model
        self.messages: list[dict[str, str]] = [dict(m) for m in messages] if messages else []
        self._api_key = generate_api_key()
        self._headers = {
            "api-key": self._api_key,
            "origin": "https://deepai.org",
            "referer": "https://deepai.org/chat",
        }
        self._client = AsyncHttpClient(random_emulation=False, **client_kwargs)

    @property
    def raw(self) -> AsyncHttpClient:
        return self._client

    def close(self) -> None:
        self._client.close()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        self.close()

    def add(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})

    async def complete(
        self,
        content: str | None = None,
        role: str = "user",
    ) -> tuple[str, dict[str, Any]]:
        """Send history (+ optional new message), return (text, {}). No usage reported."""
        if content is not None:
            self.add(role, content)
        form = build_multipart(self.messages, self.model)
        resp = await self._client.post(API_URL, multipart=form, headers=dict(self._headers))
        text = parse_body(await resp.text())
        self.add("assistant", text)
        return text, {}

    async def stream(
        self,
        content: str | None = None,
        role: str = "user",
    ) -> AsyncGenerator[str]:
        """Send history (+ optional new message), yield full text as one delta."""
        text, _ = await self.complete(content, role)
        yield text
