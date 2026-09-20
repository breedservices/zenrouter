"""Model/provider routing from models.json."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from importlib import resources
from typing import Any

from zenrouter.providers.tokens import estimate_tokens

__all__ = ["Route", "build_prompt", "estimate_tokens", "inject_system", "inject_tokens", "load_registry", "resolve"]


def load_registry() -> dict[str, Any]:
    """Load provider registry from packaged models.json."""
    path = resources.files("zenrouter.providers").joinpath("models.json")
    return json.loads(path.read_text())


@dataclass
class Route:
    provider_key: str
    provider: str
    model: str
    max_tokens: int | None
    supports_tokens: bool = False
    supports_system: bool = True


def _model_id(item: str | dict[str, Any]) -> str:
    return item["id"] if isinstance(item, dict) else item


def _effective(item: str | dict[str, Any], entry: dict[str, Any]) -> tuple[str, str, bool, bool]:
    """(model_id, provider, supports_tokens, supports_system) for a registry item."""
    if isinstance(item, dict):
        return (
            item["id"],
            item.get("provider", entry["provider"]),
            item.get("supports_tokens", entry.get("supports_tokens", False)),
            item.get("supports_system", entry.get("supports_system", True)),
        )
    return item, entry["provider"], entry.get("supports_tokens", False), entry.get("supports_system", True)


def _pick(entry: dict[str, Any]) -> tuple[str, str, bool, bool]:
    return _effective(random.choice(entry["models"]), entry)


def _find(entry: dict[str, Any], model_id: str) -> tuple[str, str, bool, bool] | None:
    for item in entry.get("models", []):
        if _model_id(item) == model_id:
            return _effective(item, entry)
    return None


def resolve(model: str | None = None, tokens: int | None = None) -> Route:
    """Route to (provider, model).

    model forms: None (random section, random model), section key
    (e.g. deepseek -> random model from it), bare id (must be unique),
    or qualified section/id (e.g. deepseek/deepseek-r1-7b).
    Ambiguous bare ids raise with qualified options. Items may override
    provider/tokens per model.

    System/token limits are prompt-injected by the caller (see build_prompt),
    so no provider switching happens here; tokens ride along for display.
    """
    reg = load_registry()
    if not reg:
        raise ValueError("models.json is empty")
    if model is None:
        key = random.choice(list(reg))
        entry = reg[key]
        model_id, provider, _supports_tokens, _supports_system = _pick(entry)
    elif "/" in model:
        key, wanted = model.split("/", 1)
        try:
            entry = reg[key]
        except KeyError:
            raise ValueError(f"Unknown section {key!r}") from None
        found = _find(entry, wanted)
        if found is None:
            raise ValueError(f"Unknown model {wanted!r} in section {key!r}")
        model_id, provider, _supports_tokens, _supports_system = found
    elif model in reg:
        key, entry = model, reg[model]
        model_id, provider, _supports_tokens, _supports_system = _pick(entry)
    else:
        hits = [(k, e) for k, e in reg.items() if _find(e, model) is not None]
        if not hits:
            raise ValueError(f"Unknown model {model!r}")
        if len(hits) > 1:
            options = ", ".join(f"{k}/{model}" for k, _ in hits)
            raise ValueError(f"Ambiguous model {model!r}. Qualify it: {options}")
        key, entry = hits[0]
        model_id, provider, _supports_tokens, _supports_system = _find(entry, model)  # type: ignore[misc]
    max_tokens = tokens
    return Route(
        provider_key=key,
        provider=provider,
        model=model_id,
        max_tokens=max_tokens,
        supports_tokens=_supports_tokens,
        supports_system=_supports_system,
    )


def inject_system(prompt: str, system: str) -> str:
    """Fold a system prompt into the user turn (providers without system role)."""
    return f"System instructions: {system}\n\n{prompt}"


def inject_tokens(prompt: str, tokens: int) -> str:
    """Fold a token limit into the user turn (providers without max_tokens)."""
    return f"{prompt}\n\n(Keep your entire response under {tokens} tokens.)"


def build_prompt(prompt: str, system: str | None = None, tokens: int | None = None) -> str:
    """Fold system + token limit into the prompt itself (fallback path)."""
    if system:
        prompt = inject_system(prompt, system)
    if tokens is not None:
        prompt = inject_tokens(prompt, tokens)
    return prompt
