from abc import ABC, abstractmethod
from domain.entities.chart_snapshot import ChartSnapshot


class ChartCaptureInterface(ABC):
    @abstractmethod
    async def capture(self, symbol: str, timeframe: str) -> ChartSnapshot:
        """Capture chart and return a ChartSnapshot with the local image path."""
