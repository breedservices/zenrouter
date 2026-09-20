"""Default prompt command."""

import typer

from zenrouter.cli import app
from zenrouter.cli.interactive import run_interactive
from zenrouter.cli.once import run_once
from zenrouter.cli.version import version_callback


@app.command()
def main(
    prompt: str | None = typer.Argument(None, help="Prompt to send."),
    model: str | None = typer.Option(None, "--model", "-m", help="Key (qwen), id, or key/id."),
    tokens: int | None = typer.Option(None, "--tokens", help="Max tokens, if provider supports it."),
    system: str | None = typer.Option(None, "--system", help="System prompt."),
    compress_prompt: bool = typer.Option(False, "--compress", "-c", help="Compress output via system instruction."),
    interactive: bool = typer.Option(False, "--interactive", "-i", help="Interactive chat."),
    version: bool | None = typer.Option(
        None, "--version", "-V", callback=version_callback, is_eager=True, help="Print version."
    ),
) -> None:
    """Send a prompt. Routes model from models.json."""
    if interactive or prompt is None:
        run_interactive(model, tokens, system, seed=prompt, compress_prompt=compress_prompt)
    else:
        run_once(prompt, model, tokens, system, compress_prompt=compress_prompt)


if __name__ == "__main__":
    main()
