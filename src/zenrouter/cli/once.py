"""Single-prompt command."""

import asyncio
import sys

import typer
from rich.console import Console
from rich.markdown import Markdown

from zenrouter.cli.app import PROVIDERS
from zenrouter.providers.compress import CAVEMAN_ULTRA
from zenrouter.providers.router import (
    estimate_tokens,
    inject_system,
    inject_tokens,
    resolve,
)


def run_once(
    prompt: str,
    model: str | None,
    tokens: int | None,
    system: str | None,
    compress_prompt: bool = False,
) -> None:
    """Send one prompt, print response."""
    route = resolve(model, tokens)
    client_cls = PROVIDERS[route.provider]
    if compress_prompt:
        system = f"{system}\n\n{CAVEMAN_ULTRA}" if system else CAVEMAN_ULTRA

    async def _main() -> None:
        final = prompt
        if system and not route.supports_system:
            final = inject_system(final, system)
        history = [{"role": "system", "content": system}] if system and route.supports_system else []
        max_tokens = tokens if route.supports_tokens else None
        if tokens is not None and not route.supports_tokens:
            final = inject_tokens(final, tokens)
        async with client_cls(model=route.model, max_tokens=max_tokens, messages=history) as ai:
            text, usage = await ai.complete(final)
            if sys.stdout.isatty():
                Console().print(Markdown(text))
            else:
                typer.echo(text)
            used = usage.get("total_tokens") or estimate_tokens(final + text)
            typer.echo(f"[tokens: {used}]", err=True)

    asyncio.run(_main())
