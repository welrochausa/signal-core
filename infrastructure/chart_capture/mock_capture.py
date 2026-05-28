from __future__ import annotations
from pathlib import Path

from domain.entities.chart_snapshot import ChartSnapshot
from domain.exceptions import CaptureError
from domain.interfaces.chart_capture import ChartCaptureInterface

_DUMMY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00"
    b"\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18"
    b"\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


class MockCapture(ChartCaptureInterface):
    """Capture stub for testing — writes a 1x1 PNG without opening a browser."""

    source_name = "mock"

    async def capture(self, symbol: str, timeframe: str) -> ChartSnapshot:
        path = Path("storage/screenshots") / f"{symbol}_{timeframe}.png"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(_DUMMY_PNG)
        except OSError as exc:
            raise CaptureError(f"Mock capture failed: {exc}") from exc
        return ChartSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            source=self.source_name,
            image_path=str(path),
        )
