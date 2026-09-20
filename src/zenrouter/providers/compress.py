"""Prompt compression via DeepAI. Caveman Ultra."""

from __future__ import annotations

from typing import Any

from zenrouter.providers.deepai import DeepAI

CAVEMAN_ULTRA = (
    "CAVEMAN ULTRA. Maximum compression. Telegraphic style. No intro. No outro. "
    "No repetition. Drop articles where safe. Keep all technical facts. "
    "Preserve code, commands, paths, URLs, names, numbers, errors, and API names exactly. "
    "Compact bullets. Important warnings stay."
)


async def compress(prompt: str, model: str = "standard", **client_kwargs: Any) -> str:
    """Compress prompt via DeepAI. Returns compressed text as the actual prompt."""
    async with DeepAI(model=model, messages=[{"role": "system", "content": CAVEMAN_ULTRA}], **client_kwargs) as ai:
        text, _ = await ai.complete(prompt)
        return text.strip()
