from dataclasses import dataclass


@dataclass(frozen=True)
class ChartSnapshot:
    symbol: str
    timeframe: str
    source: str
    image_path: str
