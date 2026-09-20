import pytest

from zenrouter.client import AsyncHttpClient, resolve_method


def test_resolve_method_all():
    for m in ["GET", "HEAD", "POST", "PUT", "DELETE", "OPTIONS", "TRACE", "PATCH", "get"]:
        assert resolve_method(m) is not None
    with pytest.raises(ValueError):
        resolve_method("BREW")


def test_default_uses_builtin_random_emulation(monkeypatch):
    seen = {}
    import wreq

    real_client = wreq.Client
    real_random = wreq.Emulation.random

    def fake_random():
        seen["random_called"] = True
        return real_random()

    def fake_client(*args, **kwargs):
        seen["kwargs"] = kwargs
        return real_client(*args, **kwargs)

    monkeypatch.setattr("wreq.Emulation.random", fake_random)
    monkeypatch.setattr("wreq.Client", fake_client)
    client = AsyncHttpClient()
    client.close()
    assert seen["random_called"] is True
    assert "emulation" in seen["kwargs"]


@pytest.mark.asyncio
async def test_all_methods_dispatch(monkeypatch):
    calls = []

    class FakeResp:
        pass

    for name in ["get", "head", "post", "put", "delete", "patch", "options", "trace"]:

        async def fake(self, url, **kw):
            calls.append((url, kw))
            return FakeResp()

        monkeypatch.setattr("wreq.Client." + name, fake)
        client = AsyncHttpClient(random_emulation=False)
        resp = await getattr(client, name)("https://example.com")
        assert isinstance(resp, FakeResp)
        client.close()
    assert len(calls) == 8
