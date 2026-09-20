from typer.testing import CliRunner

from zenrouter.cli import app

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0


def test_prompt_routes_once(monkeypatch):
    from zenrouter import cli

    seen = {}

    class FakeAI:
        def __init__(self, model=None, max_tokens=None, messages=None):
            seen.update(model=model, max_tokens=max_tokens, messages=messages)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def complete(self, prompt):
            seen["prompt"] = prompt
            return "hi", {"total_tokens": 5}

    monkeypatch.setitem(cli.PROVIDERS, "freeai", FakeAI)
    result = runner.invoke(app, ["hello there", "-m", "qwen7b", "--tokens", "20", "--system", "sys"])
    assert result.exit_code == 0
    assert "hi" in result.output
    assert seen["prompt"] == "hello there"
    assert seen["max_tokens"] == 20
    assert seen["messages"] == [{"role": "system", "content": "sys"}]
