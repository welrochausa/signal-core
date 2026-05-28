from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from pathlib import Path

from playwright.async_api import async_playwright, Page

from domain.entities.chart_snapshot import ChartSnapshot
from domain.exceptions import CaptureError
from domain.interfaces.chart_capture import ChartCaptureInterface

logger = logging.getLogger(__name__)


class BrowserCapture(ChartCaptureInterface, ABC):
    """Base class that handles Playwright lifecycle. Subclasses implement _get_url and _wait_for_chart."""

    SCREENSHOT_DIR = Path("storage/screenshots")

    def __init__(
        self,
        headless: bool = True,
        *,
        viewport_width: int = 1024,
        viewport_height: int = 576,
    ) -> None:
        self._headless = headless
        self._viewport = {"width": int(viewport_width), "height": int(viewport_height)}

    def _screenshot_filename_stem(self, symbol: str, timeframe: str) -> str:
        """Filesystem-safe stem; keeps analysis symbol separate from file path."""
        safe = re.sub(r"[^a-zA-Z0-9._-]+", "_", symbol).strip("_") or "chart"
        return f"{safe}_{timeframe}"

    async def capture(self, symbol: str, timeframe: str) -> ChartSnapshot:
        self.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        stem = self._screenshot_filename_stem(symbol, timeframe)
        image_path = str(self.SCREENSHOT_DIR / f"{stem}.png")

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self._headless)
                try:
                    context = await browser.new_context(viewport=self._viewport)
                    try:
                        page = await context.new_page()
                        await self._before_goto(page, symbol, timeframe)
                        # SPAs like TradingView rarely reach true networkidle — use domcontentloaded.
                        await page.goto(
                            self._get_url(symbol, timeframe),
                            wait_until="domcontentloaded",
                            timeout=120_000,
                        )
                        await self._wait_for_chart(page, symbol, timeframe)
                        await page.screenshot(path=image_path, full_page=False)
                    finally:
                        await context.close()
                finally:
                    await browser.close()
        except Exception as exc:
            logger.exception("Chart capture failed for %s/%s", symbol, timeframe)
            raise CaptureError(
                f"Failed to capture chart for {symbol}/{timeframe}: {exc}"
            ) from exc

        return ChartSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            source=self.source_name,
            image_path=image_path,
        )

    @property
    @abstractmethod
    def source_name(self) -> str: ...

    @abstractmethod
    def _get_url(self, symbol: str, timeframe: str) -> str: ...

    @abstractmethod
    async def _wait_for_chart(self, page: Page, symbol: str, timeframe: str) -> None: ...

    async def _before_goto(self, page: Page, symbol: str, timeframe: str) -> None:
        """Optional hook before navigating to the chart URL (e.g. establish session)."""
        return
