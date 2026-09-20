import pytest

from zenrouter.providers.compress import CAVEMAN_ULTRA, compress
from zenrouter.providers.router import build_prompt, inject_system, inject_tokens


def test_inject_helpers():
    assert inject_system("hi", "sys") == "System instructions: sys\n\nhi"
    assert inject_tokens("hi", 20) == "hi\n\n(Keep your entire response under 20 tokens.)"
    assert build_prompt("hi", system="sys", tokens=20) == inject_tokens(inject_system("hi", "sys"), 20)
    assert CAVEMAN_ULTRA.startswith("CAVEMAN ULTRA")


@pytest.mark.asyncio
async def test_compress_uses_deepai(monkeypatch):
    import zenrouter.providers.compress as c

    seen = {}

    class FakeDeepAI:
        def __init__(self, model=None, messages=None, **kw):
            seen.update(model=model, messages=messages)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def complete(self, prompt):
            seen["prompt"] = prompt
            return "compressed", {}

    monkeypatch.setattr(c, "DeepAI", FakeDeepAI)
    out = await compress("long prompt here")
    assert out == "compressed"
    assert seen["model"] == "standard"
    assert seen["messages"] == [{"role": "system", "content": CAVEMAN_ULTRA}]
    assert seen["prompt"] == "long prompt here"
