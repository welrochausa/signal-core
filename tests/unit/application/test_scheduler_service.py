from datetime import datetime

import pytest

from application.services.scheduler_service import (
    format_countdown,
    next_fire_datetime,
    parse_interval,
    seconds_until_next_fire,
)


def test_parse_interval_known():
    assert parse_interval("5m") == 5
    assert parse_interval("1H") == 60
    assert parse_interval("4h") == 240
    assert parse_interval("1d") == 1440


def test_parse_interval_unknown():
    with pytest.raises(ValueError, match="Unknown interval"):
        parse_interval("7m")


@pytest.mark.parametrize(
    ("now", "interval_min", "expected"),
    [
        (datetime(2026, 5, 11, 19, 27, 30), 5, datetime(2026, 5, 11, 19, 30, 0)),
        (datetime(2026, 5, 11, 19, 30, 0), 5, datetime(2026, 5, 11, 19, 35, 0)),
        (datetime(2026, 5, 11, 19, 30, 1), 5, datetime(2026, 5, 11, 19, 35, 0)),
        (datetime(2026, 5, 11, 19, 28, 0), 10, datetime(2026, 5, 11, 19, 30, 0)),
        (datetime(2026, 5, 11, 19, 14, 0), 15, datetime(2026, 5, 11, 19, 15, 0)),
        (datetime(2026, 5, 11, 19, 15, 0), 15, datetime(2026, 5, 11, 19, 30, 0)),
        (datetime(2026, 5, 11, 19, 5, 0), 60, datetime(2026, 5, 11, 20, 0, 0)),
        (datetime(2026, 5, 11, 19, 0, 0), 60, datetime(2026, 5, 11, 20, 0, 0)),
        (datetime(2026, 5, 11, 19, 0, 1), 60, datetime(2026, 5, 11, 20, 0, 0)),
        (datetime(2026, 5, 11, 19, 0, 0), 240, datetime(2026, 5, 11, 20, 0, 0)),
        (datetime(2026, 5, 11, 20, 0, 0), 240, datetime(2026, 5, 12, 0, 0, 0)),
        (datetime(2026, 5, 11, 15, 30, 0), 1440, datetime(2026, 5, 12, 0, 0, 0)),
        (datetime(2026, 5, 11, 0, 0, 0), 1440, datetime(2026, 5, 12, 0, 0, 0)),
    ],
)
def test_next_fire_datetime(now, interval_min, expected):
    assert next_fire_datetime(now, interval_min) == expected


def test_seconds_until_next_fire_5m():
    now = datetime(2026, 5, 11, 19, 27, 30)
    sec = seconds_until_next_fire(now, interval_minutes=5)
    assert abs(sec - 150.0) < 0.001


def test_seconds_until_next_fire_exact_boundary_advances():
    now = datetime(2026, 5, 11, 19, 30, 0)
    sec = seconds_until_next_fire(now, interval_minutes=5)
    assert sec == 300.0


def test_format_countdown():
    assert format_countdown(239) == "3m 59s"
    assert format_countdown(59) == "59s"
    assert format_countdown(3600) == "1h 0m 0s"
