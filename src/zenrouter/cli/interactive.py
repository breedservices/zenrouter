"""Interactive chat command."""

import asyncio

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown

from zenrouter.cli.app import PROVIDERS
from zenrouter.providers.compress import CAVEMAN_ULTRA
from zenrouter.providers.router import (
    estimate_tokens,
    inject_system,
    inject_tokens,
    resolve,
)


def run_interactive(
    model: str | None,
    tokens: int | None,
    system: str | None,
    seed: str | None = None,
    compress_prompt: bool = False,
) -> None:
    """Run interactive chat with history and live token totals."""
    route = resolve(model, tokens)
    client_cls = PROVIDERS[route.provider]
    console = Console()
    max_tokens = tokens if route.supports_tokens else None
    if compress_prompt:
        system = f"{system}\n\n{CAVEMAN_ULTRA}" if system else CAVEMAN_ULTRA
    history = [{"role": "system", "content": system}] if system and route.supports_system else []

    async def _main() -> None:
        async with client_cls(model=route.model, max_tokens=max_tokens, messages=history) as ai:
            console.print(f"[dim]model: {route.model} | provider: {route.provider} | /exit to quit[/dim]")
            total = 0

            async def _turn(user: str) -> None:
                nonlocal total
                if system and not route.supports_system:
                    user = inject_system(user, system)
                if tokens is not None and not route.supports_tokens:
                    user = inject_tokens(user, tokens)
                parts: list[str] = []
                if console.is_terminal:
                    console.print("[bold cyan]ai>[/bold cyan]")
                    with Live(Markdown(""), console=console, refresh_per_second=10) as live:
                        async for delta in ai.stream(user):
                            parts.append(delta)
                            live.update(Markdown("".join(parts)))
                else:
                    console.print("[bold cyan]ai> [/bold cyan]", end="")
                    async for delta in ai.stream(user):
                        console.print(delta, end="")
                        parts.append(delta)
                    console.print()
                    text = "".join(parts)
                turn = estimate_tokens(user + text)
                total += turn
                console.print(f"[dim]tokens: ~{turn} | total: ~{total}[/dim]")

            if seed:
                console.print(f"[bold green]you> [/bold green]{seed}")
                await _turn(seed)
            while True:
                try:
                    user = console.input("[bold green]you> [/bold green]")
                except (EOFError, KeyboardInterrupt):
                    break
                if not user.strip():
                    continue
                if user.strip().lower() in ("/exit", "/quit", ":q"):
                    break
                await _turn(user)

    asyncio.run(_main())
