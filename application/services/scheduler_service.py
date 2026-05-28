from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Awaitable, Callable

logger = logging.getLogger("scheduler")

VALID_INTERVALS: dict[str, int] = {
    "1m": 1,
    "2m": 2,
    "5m": 5,
    "10m": 10,
    "15m": 15,
    "30m": 30,
    "1h": 60,
    "4h": 240,
    "1d": 1440,
}

def parse_interval(interval: str) -> int:
    """Return interval length in minutes (60 for 1h, 1440 for 1d)."""
    key = interval.strip().lower()
    if key not in VALID_INTERVALS:
        allowed = ", ".join(sorted(VALID_INTERVALS))
        raise ValueError(f"Unknown interval '{interval}'. Allowed: {allowed}")
    return VALID_INTERVALS[key]


def format_countdown(total_seconds: int) -> str:
    if total_seconds < 0:
        total_seconds = 0
    h, rem = divmod(total_seconds, 3600)
    m, s = divmod(rem, 60)
    parts: list[str] = []
    if h:
        parts.append(f"{h}h")
    if m or h:
        parts.append(f"{m}m")
    parts.append(f"{s}s")
    return " ".join(parts)


def next_fire_datetime(now: datetime, interval_minutes: int) -> datetime:
    """
    Next wall-clock-aligned moment strictly after `now`.

    Slots repeat from local midnight every ``interval_minutes`` minutes.
    ``1d`` (1440 min) → next calendar day at 00:00:00; ``4h`` (240 min) → 00:00, 04:00, …, 20:00.
    """
    period_seconds = interval_minutes * 60
    if period_seconds <= 0:
        raise ValueError("interval_minutes must be positive")

    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elapsed_sec = (now - midnight).total_seconds()
    rem = elapsed_sec % period_seconds
    if rem < 1e-9 or abs(rem - period_seconds) < 1e-9:
        rem = 0.0
    if rem == 0.0:
        wait_sec = period_seconds
    else:
        wait_sec = period_seconds - rem
    return now + timedelta(seconds=wait_sec)


def seconds_until_next_fire(now: datetime | None = None, *, interval_minutes: int) -> float:
    """Seconds from `now` until the next aligned fire time."""
    if now is None:
        now = datetime.now()
    nxt = next_fire_datetime(now, interval_minutes)
    return max(0.0, (nxt - now).total_seconds())


async def run_on_interval(
    execute: Callable[..., Awaitable[dict]],
    *,
    symbol: str,
    timeframe: str,
    channels: list[str],
    interval_key: str,
    strategy_name: str,
    sleep_fn: Callable[[float], Awaitable[None]] | None = None,
) -> None:
    """
    Run analysis at fixed wall-clock-aligned intervals.

    Repeatedly calls ``execute(symbol=..., timeframe=..., channels=...)`` at each
    aligned tick. While waiting for the next tick, logs roughly once per second
    with the remaining countdown.

    **Per-tick failures:** any ``Exception`` raised by ``execute`` is logged with
    traceback and **does not** stop the loop; the scheduler continues until
    ``KeyboardInterrupt`` or process exit. Failures during setup (e.g. before the
    loop) are not caught here and propagate to the caller.
    """
    interval_minutes = parse_interval(interval_key)
    label = f"{symbol} · {timeframe} · {strategy_name}"
    sleep = sleep_fn or asyncio.sleep
    run_count = 0

    while True:
        wait_total = int(seconds_until_next_fire(interval_minutes=interval_minutes) + 0.999)
        if wait_total <= 0:
            wait_total = 1

        for remaining in range(wait_total, 0, -1):
            logger.info("Next run in %s  (%s)", format_countdown(remaining), label)
            await sleep(1.0)

        run_count += 1
        logger.info("Firing analysis #%s  (%s)", run_count, label)
        try:
            await execute(symbol=symbol, timeframe=timeframe, channels=channels)
        except Exception as exc:
            logger.error("Analysis failed: %s", exc, exc_info=True)
