from playwright.async_api import Page
from infrastructure.chart_capture.browser_capture import BrowserCapture


class InvestingCapture(BrowserCapture):
    source_name = "investing"

    BASE_URL = "https://www.investing.com/charts/advanced-chart"

    def _get_url(self, symbol: str, timeframe: str) -> str:
        return self.BASE_URL

    async def _wait_for_chart(self, page: Page, symbol: str, timeframe: str) -> None:
        await page.wait_for_selector("#container", timeout=15_000)
        await page.wait_for_timeout(3_000)
