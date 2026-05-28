# v2 — Chart Capture Adapters

**Goal:** Implement all `ChartCaptureInterface` adapters using Playwright. The application layer must never know which source is being used.

**Depends on:** v1 (domain interfaces and `ChartSnapshot` entity)

---

## 2.1 Install Dependencies

```
playwright==1.44.*
```

After install:
```bash
playwright install chromium
```

---

## 2.2 Base Browser Capture

### `infrastructure/chart_capture/browser_capture.py`

Shared Playwright logic reused by all concrete captures.

```python
from abc import ABC, abstractmethod
from pathlib import Path
from playwright.async_api import async_playwright, Page
from domain.entities.chart_snapshot import ChartSnapshot
from domain.interfaces.chart_capture import ChartCaptureInterface

class BrowserCapture(ChartCaptureInterface, ABC):
    """Base class that handles Playwright lifecycle. Subclasses implement _get_url and _wait_for_chart."""

    SCREENSHOT_DIR = Path("storage/screenshots")

    def __init__(self, headless: bool = True) -> None:
        self._headless = headless

    async def capture(self, symbol: str, timeframe: str) -> ChartSnapshot:
        self.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        image_path = str(self.SCREENSHOT_DIR / f"{symbol}_{timeframe}.png")

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self._headless)
            page = await browser.new_page(viewport={"width": 1920, "height": 1080})
            await page.goto(self._get_url(symbol, timeframe), wait_until="networkidle")
            await self._wait_for_chart(page, symbol, timeframe)
            await page.screenshot(path=image_path, full_page=False)
            await browser.close()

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
```

---

## 2.3 TradingView Adapter

### `infrastructure/chart_capture/trading_view_capture.py`

```python
from playwright.async_api import Page
from infrastructure.chart_capture.browser_capture import BrowserCapture

TIMEFRAME_MAP = {
    "1m": "1", "3m": "3", "5m": "5", "15m": "15",
    "30m": "30", "1h": "60", "4h": "240", "1d": "D",
}

class TradingViewCapture(BrowserCapture):
    source_name = "tradingView"

    def _get_url(self, symbol: str, timeframe: str) -> str:
        tf = TIMEFRAME_MAP.get(timeframe, "5")
        return f"https://www.tradingview.com/chart/?symbol={symbol}&interval={tf}"

    async def _wait_for_chart(self, page: Page, symbol: str, timeframe: str) -> None:
        # Wait for the canvas element that renders the chart
        await page.wait_for_selector("canvas.chart-markup-table", timeout=15_000)
        await page.wait_for_timeout(2_000)  # allow indicators to render
```

---

## 2.4 Investing.com Adapter

### `infrastructure/chart_capture/investing_capture.py`

```python
from playwright.async_api import Page
from infrastructure.chart_capture.browser_capture import BrowserCapture

class InvestingCapture(BrowserCapture):
    source_name = "investing"

    BASE_URL = "https://www.investing.com/charts/advanced-chart"

    def _get_url(self, symbol: str, timeframe: str) -> str:
        return self.BASE_URL  # symbol selected via UI interaction

    async def _wait_for_chart(self, page: Page, symbol: str, timeframe: str) -> None:
        await page.wait_for_selector("#container", timeout=15_000)
        await page.wait_for_timeout(3_000)
```

---

## 2.5 Source Registration Map

In `app/container.py` (wired in v7):

```python
from infrastructure.chart_capture.trading_view_capture import TradingViewCapture
from infrastructure.chart_capture.investing_capture import InvestingCapture

CHART_CAPTURES: dict[str, ChartCaptureInterface] = {
    "tradingView": TradingViewCapture(headless=True),
    "investing": InvestingCapture(headless=True),
}
```

---

## Acceptance Criteria

- [ ] `TradingViewCapture.capture("WINM26", "5m")` returns a `ChartSnapshot` with a valid `image_path` pointing to an existing PNG file.
- [ ] Screenshot is saved to `storage/screenshots/WINM26_5m.png`.
- [ ] `BrowserCapture` cannot be instantiated directly (abstract).
- [ ] Adding a new source requires only: subclass `BrowserCapture` + register in `CHART_CAPTURES`.
- [ ] No imports from `application/` or `domain/strategies/` inside this module.
