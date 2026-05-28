from __future__ import annotations

from typing import Any


def missing_tradingview_credentials_message(source: str, cfg: Any | None = None) -> str | None:
    """
    If ``source`` is ``tradingView``, require non-empty TRADINGVIEW_EMAIL and
    TRADINGVIEW_PASSWORD on ``cfg`` (defaults to ``app.config.config``).

    Returns an English error line for the CLI, or ``None`` when OK / not applicable.
    """
    if source != "tradingView":
        return None
    if cfg is None:
        from app.config import config as cfg
    email = (getattr(cfg, "TRADINGVIEW_EMAIL", None) or "").strip()
    password = (getattr(cfg, "TRADINGVIEW_PASSWORD", None) or "").strip()
    if email and password:
        return None
    return (
        "--source tradingView requires TRADINGVIEW_EMAIL and TRADINGVIEW_PASSWORD "
        "in .env (both non-empty)."
    )
