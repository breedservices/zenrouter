"""Async HTTP client over wreq. All methods + built-in random emulation."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any, Self

import wreq
from wreq import Emulation, Method

_METHODS = {
    "GET": Method.GET,
    "HEAD": Method.HEAD,
    "POST": Method.POST,
    "PUT": Method.PUT,
    "DELETE": Method.DELETE,
    "OPTIONS": Method.OPTIONS,
    "TRACE": Method.TRACE,
    "PATCH": Method.PATCH,
}


def resolve_method(method: str | Method) -> Method:
    """Resolve str/Method to wreq Method. Raises ValueError on unknown."""
    if isinstance(method, Method):
        return method
    try:
        return _METHODS[method.upper()]
    except KeyError:
        raise ValueError(f"Unsupported method: {method!r}. Use one of {sorted(_METHODS)}") from None


class AsyncHttpClient:
    """Thin async wrapper around wreq.Client.

    Default: wreq built-in random emulation per instance (TLS + UA).
    Pass emulation=... or user_agent="..." to override.
    """

    def __init__(
        self,
        *,
        random_emulation: bool = True,
        emulation: Emulation | None = None,
        user_agent: str | None = None,
        timeout: float | None = None,
        **client_kwargs: Any,
    ) -> None:
        if emulation is None and random_emulation and user_agent is None:
            emulation = Emulation.random()
        kwargs: dict[str, Any] = dict(client_kwargs)
        if emulation is not None:
            kwargs["emulation"] = emulation
        if user_agent is not None:
            kwargs["user_agent"] = user_agent
        if timeout is not None:
            kwargs["timeout"] = timedelta(seconds=timeout)
        self._client = wreq.Client(**kwargs)

    @property
    def raw(self) -> wreq.Client:
        """Underlying wreq.Client."""
        return self._client

    def close(self) -> None:
        self._client.close()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        self.close()

    async def request(self, method: str | Method, url: str, **kwargs: Any) -> wreq.Response:
        """Send any-method request. kwargs = wreq Request (headers, json, body, ...)."""
        return await self._client.request(resolve_method(method), url, **kwargs)

    async def get(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.get(url, **kwargs)

    async def head(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.head(url, **kwargs)

    async def post(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.post(url, **kwargs)

    async def put(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.put(url, **kwargs)

    async def delete(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.delete(url, **kwargs)

    async def patch(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.patch(url, **kwargs)

    async def options(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.options(url, **kwargs)

    async def trace(self, url: str, **kwargs: Any) -> wreq.Response:
        return await self._client.trace(url, **kwargs)


async def fetch_text(method: str, url: str, headers: Mapping[str, str] | None = None) -> tuple[int, str]:
    """One-shot request with random emulation. Returns (status, text)."""
    async with AsyncHttpClient() as client:
        resp = await client.request(method, url, headers=dict(headers) if headers else {})
        return resp.status.as_int(), await resp.text()
