import pytest

from zenrouter.providers.router import estimate_tokens, resolve


def test_resolve_default_first_provider(monkeypatch):
    import random as _random

    monkeypatch.setattr(_random, "choice", lambda seq: seq[0])
    route = resolve()
    assert route.provider_key == "qwen"
    assert route.model == "qwen7b"
    assert route.max_tokens is None


def test_resolve_section_picks_random(monkeypatch):
    import random as _random

    monkeypatch.setattr(_random, "choice", lambda seq: seq[-1])
    assert resolve("qwen").model == "Qwen/Qwen3-235B-A22B"


def test_resolve_model_key_and_id(monkeypatch):
    import random as _random

    monkeypatch.setattr(_random, "choice", lambda seq: seq[0])
    assert resolve("qwen").model == "qwen7b"
    assert resolve("qwen7b").model == "qwen7b"
    with pytest.raises(ValueError):
        resolve("nope")


def test_tokens_no_switching_injection(monkeypatch):
    import zenrouter.providers.router as r

    monkeypatch.setattr(
        r,
        "load_registry",
        lambda: {
            "plain": {"provider": "freeai", "supports_tokens": False, "models": ["m1"]},
        },
    )
    route = resolve("plain", tokens=50)
    assert (route.provider_key, route.model, route.max_tokens) == ("plain", "m1", 50)


def test_build_prompt_injection():
    from zenrouter.providers.router import build_prompt

    assert build_prompt("hi") == "hi"
    assert build_prompt("hi", system="sys") == "System instructions: sys\n\nhi"
    assert build_prompt("hi", tokens=20).endswith("(Keep your entire response under 20 tokens.)")
    full = build_prompt("hi", system="sys", tokens=20)
    assert full.startswith("System instructions: sys") and "20 tokens" in full


def test_resolve_qualified_and_ambiguous(monkeypatch):
    import zenrouter.providers.router as r

    monkeypatch.setattr(
        r,
        "load_registry",
        lambda: {
            "a": {"provider": "freeai", "models": ["m1", "shared"]},
            "b": {"provider": "other", "models": ["m2", "shared"]},
        },
    )
    route = resolve("a/shared")
    assert (route.provider_key, route.model) == ("a", "shared")
    with pytest.raises(ValueError, match="Ambiguous"):
        resolve("shared")
    with pytest.raises(ValueError, match="Unknown section"):
        resolve("c/m1")
    with pytest.raises(ValueError, match="Unknown model"):
        resolve("a/nope")


def test_estimate_tokens():
    assert estimate_tokens("") == 1
    assert estimate_tokens("abcd" * 10) == 10


def test_per_model_provider_override(monkeypatch):
    import random as _random

    import zenrouter.providers.router as r

    monkeypatch.setattr(
        r,
        "load_registry",
        lambda: {
            "fam": {
                "provider": "freeai",
                "supports_tokens": True,
                "models": ["m1", {"id": "m2", "provider": "cloudflare", "supports_tokens": False}],
            }
        },
    )
    assert resolve("fam/m2").provider == "cloudflare"
    assert resolve("m2").provider == "cloudflare"
    monkeypatch.setattr(_random, "choice", lambda seq: seq[-1])
    route = resolve("fam")
    assert (route.model, route.provider) == ("m2", "cloudflare")
    # tokens with override lacking support switches section
    monkeypatch.setattr(
        r,
        "load_registry",
        lambda: {
            "fam": {
                "provider": "freeai",
                "supports_tokens": True,
                "models": [{"id": "m2", "provider": "cloudflare", "supports_tokens": False}],
            },
            "pro": {"provider": "freeai", "supports_tokens": True, "models": ["m9"]},
        },
    )
    route = resolve("fam/m2", tokens=10)
    assert (route.provider_key, route.model, route.max_tokens) == ("fam", "m2", 10)
