"""--version flag."""

import typer

from zenrouter import __version__


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        typer.echo(__version__)
        raise typer.Exit()
