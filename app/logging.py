"""Terminal logging setup using Rich (colored levels, aligned columns, tracebacks)."""

from __future__ import annotations

import logging

from rich.console import Console
from rich.logging import RichHandler


def setup_logging(level: str = "INFO") -> None:
    """Configure root logging with a RichHandler (stderr, colors, rich tracebacks)."""
    numeric_level = getattr(logging, level.upper().strip(), logging.INFO)
    if not isinstance(numeric_level, int):
        numeric_level = logging.INFO

    console = Console(stderr=True)
    logging.basicConfig(
        level=numeric_level,
        format="%(message)s",
        datefmt="[%H:%M:%S]",
        handlers=[
            RichHandler(
                console=console,
                rich_tracebacks=True,
                tracebacks_show_locals=False,
                show_path=False,
                markup=True,
                show_time=True,
                show_level=True,
            )
        ],
        force=True,
    )
