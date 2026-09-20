"""free.ai provider client over wreq. History + tokens, stream and non-stream."""

from __future__ import annotations

from collections.abc import AsyncGenerator, Mapping, Sequence
from typing import Any, Self

from zenrouter.client import AsyncHttpClient

API_URL = "https://api.free.ai/v1/chat/"
DEFAULT_MODEL = "qwen7b"

_HEADERS = {
    "content-type": "application/json",
    "origin": "https://free.ai",
    "referer": "https://free.ai/",
}


def build_payload(
    messages: Sequence[Mapping[str, str]],
    model: str = DEFAULT_MODEL,
    stream: bool = False,
    max_tokens: int | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Build free.ai chat payload. History = full messages list each call."""
    payload: dict[str, Any] = {
        "model": model,
        "stream": stream,
        "lang": lang,
        "messages": [dict(m) for m in messages],
        "work_session_id": "",
        "work_mode": False,
    }
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    return payload


def parse_sse_deltas(body: str) -> list[str]:
    """Extract content deltas from SSE stream body. Skips [DONE]."""
    import json

    deltas: list[str] = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            continue
        try:
            chunk = json.loads(data)
        except ValueError:
            continue
        for choice in chunk.get("choices", []):
            content = choice.get("delta", {}).get("content")
            if content:
                deltas.append(content)
    return deltas


class FreeAI:
    """Async free.ai chat client. Holds message history."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        lang: str = "en",
        max_tokens: int | None = None,
        messages: Sequence[Mapping[str, str]] | None = None,
        **client_kwargs: Any,
    ) -> None:
        self.model = model
        self.lang = lang
        self.max_tokens = max_tokens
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

    async def complete(
        self,
        content: str | None = None,
        role: str = "user",
        max_tokens: int | None = None,
    ) -> tuple[str, dict[str, Any]]:
        """Send history (+ optional new message), return (text, usage). Appends both turns."""
        if content is not None:
            self.add(role, content)
        payload = build_payload(
            self.messages,
            model=self.model,
            stream=False,
            max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
            lang=self.lang,
        )
        resp = await self._client.post(API_URL, json=payload, headers=dict(_HEADERS))
        data = await resp.json()
        text: str = data["choices"][0]["message"]["content"]
        self.add("assistant", text)
        return text, data.get("usage", {})

    async def stream(
        self,
        content: str | None = None,
        role: str = "user",
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str]:
        """Send history (+ optional new message), yield content deltas. Appends both turns."""
        if content is not None:
            self.add(role, content)
        payload = build_payload(
            self.messages,
            model=self.model,
            stream=True,
            max_tokens=max_tokens if max_tokens is not None else self.max_tokens,
            lang=self.lang,
        )
        resp = await self._client.post(API_URL, json=payload, headers=dict(_HEADERS))
        body = await resp.text()
        parts: list[str] = []
        for delta in parse_sse_deltas(body):
            parts.append(delta)
            yield delta
        self.add("assistant", "".join(parts))
