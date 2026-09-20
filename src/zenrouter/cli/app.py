"""Typer app. Commands self-register on import."""

import typer

from zenrouter.providers import PROVIDERS

app = typer.Typer(help="zenrouter CLI", no_args_is_help=True)

__all__ = ["PROVIDERS", "app"]
