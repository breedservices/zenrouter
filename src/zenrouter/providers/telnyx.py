"""Telnyx free inference provider. OpenAI-style, stream-only, system + tokens."""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator, Mapping, Sequence
from typing import Any, Self

from zenrouter.client import AsyncHttpClient
from zenrouter.providers.freeai import parse_sse_deltas

API_URL = "https://telnyx.com/api/inference"
DEFAULT_MODEL = "moonshotai/Kimi-K2.6"

_HEADERS = {
    "content-type": "application/json",
    "origin": "https://telnyx.com",
    "referer": "https://telnyx.com/",
}


def extract_usage(body: str) -> dict[str, Any]:
    """Usage object from final stream chunk, else {}."""
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        try:
            chunk = json.loads(line[5:].strip())
        except ValueError:
            continue
        usage = chunk.get("usage")
        if isinstance(usage, dict) and usage.get("total_tokens"):
            return usage
    return {}


class Telnyx:
    """Async Telnyx chat client. Holds message history."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        max_tokens: int | None = None,
        temperature: float = 0.7,
        messages: Sequence[Mapping[str, str]] | None = None,
        **client_kwargs: Any,
    ) -> None:
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.messages: list[dict[str, str]] = [dict(m) for m in messages] if messages else []
        self._client = AsyncHttpClient(**client_kwargs)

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

    def _payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": list(self.messages),
            "temperature": self.temperature,
            "stream": True,
        }
        if self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
        return payload

    async def complete(
        self,
        content: str | None = None,
        role: str = "user",
    ) -> tuple[str, dict[str, Any]]:
        """Send history (+ optional new message), return (text, usage)."""
        if content is not None:
            self.add(role, content)
        resp = await self._client.post(API_URL, json=self._payload(), headers=dict(_HEADERS))
        body = await resp.text()
        text = "".join(parse_sse_deltas(body))
        self.add("assistant", text)
        return text, extract_usage(body)

    async def stream(
        self,
        content: str | None = None,
        role: str = "user",
    ) -> AsyncGenerator[str]:
        """Send history (+ optional new message), yield live deltas."""
        if content is not None:
            self.add(role, content)
        resp = await self._client.post(API_URL, json=self._payload(), headers=dict(_HEADERS))
        parts: list[str] = []
        for delta in parse_sse_deltas(await resp.text()):
            parts.append(delta)
            yield delta
        self.add("assistant", "".join(parts))
