from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class StrategyConfig:
    strategy: str
    processor: str
    channels: list[str]
    source: str
    symbol: str
    timeframe: str
    market: str
    asset_type: str
    risk_profile: str
    max_daily_loss: float
    trade_size: int
