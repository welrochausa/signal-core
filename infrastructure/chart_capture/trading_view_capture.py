from __future__ import annotations

import asyncio
import logging
import re
import sys
from urllib.parse import quote

from pathlib import Path

from playwright.async_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)

from domain.entities.chart_snapshot import ChartSnapshot
from domain.exceptions import CaptureError
from infrastructure.chart_capture.browser_capture import BrowserCapture

logger = logging.getLogger(__name__)

TIMEFRAME_MAP = {
    "1m": "1",
    "3m": "3",
    "5m": "5",
    "15m": "15",
    "30m": "30",
    "1h": "60",
    "4h": "240",
    "1d": "D",
}

_SIGNIN_URL = "https://www.tradingview.com/accounts/signin/"
_OVERLAP_ROOT = "#overlap-manager-root"

# TV changes class names often. One compound selector = one Playwright wait (avoids 30s × N sequential timeouts).
_CHART_CANVAS_SELECTOR_GROUP = (
    ".chart-markup-table canvas, canvas.chart-markup-table, "
    "#tv_chart_container canvas, div.layout__area--center canvas"
)


class TradingViewCapture(BrowserCapture):
    source_name = "tradingView"

    def __init__(
        self,
        headless: bool = True,
        *,
        tradingview_email: str = "",
        tradingview_password: str = "",
        storage_state_path: str = "storage/tradingview_state.json",
        viewport_width: int = 1024,
        viewport_height: int = 576,
    ) -> None:
        super().__init__(
            headless,
            viewport_width=viewport_width,
            viewport_height=viewport_height,
        )
        self._tv_email = (tradingview_email or "").strip()
        self._tv_password = tradingview_password or ""
        self._storage_state_path = storage_state_path
        # When True (set by CLI ``schedule`` + tradingView), browser stays open between interval ticks.
        self._keep_browser_open = False
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None

    def set_keep_browser_open(self, keep: bool) -> None:
        self._keep_browser_open = bool(keep)

    async def close_persistent_browser(self) -> None:
        """Tear down long-lived Playwright resources (call when scheduler stops)."""
        if self._page is not None:
            try:
                await self._page.close()
            except Exception:
                pass
            self._page = None
        if self._context is not None:
            try:
                await self._context.close()
            except Exception:
                pass
            self._context = None
        if self._browser is not None:
            try:
                await self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright is not None:
            try:
                await self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
        logger.info("TradingView: persistent browser stopped")

    async def capture(self, symbol: str, timeframe: str) -> ChartSnapshot:
        """
        One-shot capture (``run`` / default), or persistent capture (``schedule`` + tradingView):
        reuses the same browser tab between ticks — wait interval → reload chart → screenshot → AI,
        without closing Chromium until the scheduler exits.
        """
        if self._keep_browser_open:
            return await self._capture_persistent(symbol, timeframe)
        return await self._capture_one_shot(symbol, timeframe)

    async def _capture_one_shot(self, symbol: str, timeframe: str) -> ChartSnapshot:
        """
        Opens Playwright, optional login, chart, screenshot, then closes everything
        (same lifecycle as ``BrowserCapture.capture`` but with TV session file).
        """
        self.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        stem = self._screenshot_filename_stem(symbol, timeframe)
        image_path = str(self.SCREENSHOT_DIR / f"{stem}.png")
        state_path = Path(self._storage_state_path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        has_creds = bool(self._tv_email and self._tv_password)
        try:
            use_saved = has_creds and state_path.is_file() and state_path.stat().st_size > 20
        except OSError:
            use_saved = False

        # Leftover Chromium from ``run --keep-browser`` / interrupted schedule — tear down before a fresh session.
        await self.close_persistent_browser()

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self._headless)
                context = None
                try:
                    ctx_opts: dict = {"viewport": dict(self._viewport)}
                    if use_saved:
                        ctx_opts["storage_state"] = str(state_path)
                        logger.info(
                            "TradingView: reusing saved session (%s); login UI skipped",
                            state_path,
                        )
                    context = await browser.new_context(**ctx_opts)

                    page = await context.new_page()
                    try:
                        if not use_saved:
                            await self._before_goto(page, symbol, timeframe)
                        await page.goto(
                            self._get_url(symbol, timeframe),
                            wait_until="domcontentloaded",
                            timeout=120_000,
                        )
                        await self._wait_for_chart(page, symbol, timeframe)
                        await page.screenshot(path=image_path, full_page=False)
                        if has_creds:
                            await context.storage_state(path=str(state_path))
                            logger.info("TradingView: session refreshed in %s", state_path)
                    finally:
                        await page.close()
                finally:
                    if context is not None:
                        await context.close()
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

    async def _capture_persistent(self, symbol: str, timeframe: str) -> ChartSnapshot:
        self.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        stem = self._screenshot_filename_stem(symbol, timeframe)
        image_path = str(self.SCREENSHOT_DIR / f"{stem}.png")
        state_path = Path(self._storage_state_path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        has_creds = bool(self._tv_email and self._tv_password)
        try:
            use_saved_file = has_creds and state_path.is_file() and state_path.stat().st_size > 20
        except OSError:
            use_saved_file = False

        try:
            if self._playwright is None:
                self._playwright = await async_playwright().start()
            if self._browser is None:
                self._browser = await self._playwright.chromium.launch(headless=self._headless)
                logger.info("TradingView: persistent Chromium launched")
            if self._context is None:
                ctx_opts: dict = {"viewport": dict(self._viewport)}
                if use_saved_file:
                    ctx_opts["storage_state"] = str(state_path)
                    logger.info(
                        "TradingView: persistent — cookies from %s (login UI skipped on this tab)",
                        state_path,
                    )
                self._context = await self._browser.new_context(**ctx_opts)
            if self._page is not None and self._page.is_closed():
                logger.info("TradingView: persistent tab was closed; opening a new tab")
                self._page = None
            if self._page is None:
                self._page = await self._context.new_page()
                logger.info("TradingView: persistent tab ready")

            page = self._page

            if has_creds and not use_saved_file:
                await self._before_goto(page, symbol, timeframe)

            await page.goto(
                self._get_url(symbol, timeframe),
                wait_until="domcontentloaded",
                timeout=120_000,
            )
            await self._wait_for_chart(page, symbol, timeframe)
            await page.screenshot(path=image_path, full_page=False)
            if has_creds and self._context is not None:
                await self._context.storage_state(path=str(state_path))
                logger.info("TradingView: session refreshed in %s", state_path)
        except Exception as exc:
            await self.close_persistent_browser()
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

    async def _console_confirm_continue(self, message: str) -> None:
        """When the browser window is visible, block until the user presses Enter (e.g. after captcha)."""
        if self._headless:
            return

        def _prompt() -> None:
            sys.stderr.write("\n")
            sys.stderr.write(message.rstrip() + "\n")
            sys.stderr.write(">>> Pressione Enter para continuar... \n")
            sys.stderr.flush()
            try:
                sys.stdin.readline()
            except EOFError:
                logger.warning("TradingView: stdin fechado; seguindo sem confirmação no terminal.")

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, _prompt)

    async def _submit_tradingview_login(self, page: Page, pwd_loc: Locator) -> None:
        """TradingView email form: several DOM variants; Enter on password often submits the form."""
        errors: list[str] = []

        async def _try(name: str, action) -> bool:
            try:
                await action()
                logger.info("TradingView: login submit (%s)", name)
                return True
            except Exception as exc:
                errors.append(f"{name}: {exc!s}")
                return False

        if await _try(
            "role_button",
            lambda: page.get_by_role(
                "button",
                name=re.compile(r"sign\s*in|log\s*in|entrar", re.I),
            ).first.click(timeout=18_000, force=True),
        ):
            return

        if await _try(
            "button_has_text",
            lambda: page.locator("button").filter(
                has_text=re.compile(r"sign\s*in|log\s*in|entrar", re.I)
            ).first.click(timeout=15_000, force=True),
        ):
            return

        if await _try(
            "type_submit",
            lambda: page.locator('button[type="submit"]').first.click(timeout=15_000, force=True),
        ):
            return

        if await _try(
            "button_has_text_short",
            lambda: page.locator(
                'button:has-text("Sign in"), button:has-text("Entrar"), button:has-text("Log in")'
            ).first.click(timeout=15_000, force=True),
        ):
            return

        if await _try("password_enter", lambda: pwd_loc.press("Enter")):
            return

        if await _try("keyboard_enter", lambda: page.keyboard.press("Enter")):
            return

        raise CaptureError(
            "TradingView: não foi possível acionar o envio do login (botão Sign in não encontrado "
            "ou bloqueado). Resolva captcha no navegador e use HEADLESS=false. "
            f"Detalhes: {' | '.join(errors[:5])}"
        )

    def _get_url(self, symbol: str, timeframe: str) -> str:
        tf = TIMEFRAME_MAP.get(timeframe, "5")
        qsym = quote(symbol, safe="")
        return f"https://www.tradingview.com/chart/?symbol={qsym}&interval={tf}"

    async def _wait_for_chart(self, page: Page, _symbol: str, _timeframe: str) -> None:
        logger.info("TradingView: waiting for chart canvas to mount…")
        await page.wait_for_timeout(400)

        last_err: Exception | None = None
        loc = page.locator(_CHART_CANVAS_SELECTOR_GROUP).first
        try:
            await loc.wait_for(state="attached", timeout=45_000)
            logger.info("TradingView: chart canvas attached")
            await self._dismiss_chart_popups(page)
            try:
                await loc.wait_for(state="visible", timeout=6_000)
            except PlaywrightTimeoutError:
                logger.warning(
                    "TradingView: canvas not yet 'visible'; continuing (WebGL may still paint).",
                )
            await page.wait_for_timeout(450)
            await self._dismiss_chart_popups(page)
            return
        except PlaywrightTimeoutError as exc:
            last_err = exc

        try:
            fb = page.locator("[class*='chart'] canvas").first
            await fb.wait_for(state="attached", timeout=18_000)
            logger.info("TradingView: chart canvas attached (broad fallback)")
            await self._dismiss_chart_popups(page)
            await page.wait_for_timeout(450)
            return
        except PlaywrightTimeoutError as exc:
            last_err = exc

        try:
            fb = page.locator("div.layout__area--center").locator("canvas").first
            await fb.wait_for(state="attached", timeout=18_000)
            logger.info("TradingView: chart canvas attached (layout center fallback)")
            await self._dismiss_chart_popups(page)
            await page.wait_for_timeout(450)
            return
        except PlaywrightTimeoutError as exc:
            last_err = exc

        raise TimeoutError(
            "TradingView chart canvas did not appear (selectors exhausted). "
            "Confirm the symbol opens a chart in the browser, dismiss any dialog, "
            "and that the page is not stuck on login or an error screen."
        ) from last_err

    async def _dismiss_chart_popups(self, page: Page) -> None:
        """Close in-chart overlays (e.g. tips) — scoped to TradingView overlap layer."""
        root = page.locator(_OVERLAP_ROOT)
        if await root.count() == 0:
            return

        await page.wait_for_timeout(280)

        try:
            close_btn = root.get_by_role("button", name=re.compile(r"^close$", re.I))
            if await close_btn.count() > 0:
                first = close_btn.first
                if await first.is_visible(timeout=1_800):
                    await first.click(timeout=3_000)
                    logger.info("TradingView: dismissed chart popup (Close button)")
                    await page.wait_for_timeout(250)
                    return
        except PlaywrightTimeoutError:
            pass
        except Exception:
            pass

        try:
            btn = root.locator('button[class*="closeButton"]').first
            if await btn.is_visible(timeout=1_200):
                await btn.click(timeout=3_000)
                logger.info("TradingView: dismissed chart popup (closeButton class)")
                await page.wait_for_timeout(250)
                return
        except PlaywrightTimeoutError:
            pass
        except Exception:
            pass

        for _ in range(2):
            try:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(250)
            except Exception:
                break

    async def _before_goto(self, page: Page, _symbol: str, _timeframe: str) -> None:
        if not self._tv_email or not self._tv_password:
            return

        logger.info("TradingView: opening sign-in (credentials from .env)")

        try:
            await page.goto(_SIGNIN_URL, wait_until="domcontentloaded", timeout=60_000)
            await page.wait_for_timeout(800)

            for label in ("Accept all", "Aceitar tudo", "Accept", "Aceitar"):
                btn = page.get_by_role("button", name=re.compile(re.escape(label), re.I))
                if await btn.count() > 0:
                    try:
                        await btn.first.click(timeout=2_000)
                        await page.wait_for_timeout(400)
                        break
                    except PlaywrightTimeoutError:
                        pass

            email_tab = page.get_by_role("button", name=re.compile(r"^Email$", re.I))
            if await email_tab.count() > 0:
                try:
                    await email_tab.first.click(timeout=5_000)
                    await page.wait_for_timeout(500)
                except PlaywrightTimeoutError:
                    pass

            user_loc = page.locator(
                'input[type="email"], input#id_username, input[name="username"], '
                'input[autocomplete="username"]'
            ).first
            await user_loc.wait_for(state="visible", timeout=20_000)
            await user_loc.fill(self._tv_email)

            pwd_loc = page.locator('input[type="password"]').first
            await pwd_loc.wait_for(state="visible", timeout=10_000)
            await pwd_loc.fill(self._tv_password)

            await self._console_confirm_continue(
                "Se aparecer captcha na tela de login, resolva no navegador. "
                "Quando estiver tudo certo para enviar o login, confirme abaixo."
            )

            await self._submit_tradingview_login(page, pwd_loc)

            await self._console_confirm_continue(
                "Se aparecer nova verificação ou captcha após enviar o login, resolva no navegador. "
                "Quando a sessão estiver concluída, confirme abaixo."
            )

            # networkidle quase nunca ocorre no TradingView (WebSockets/analytics sempre ativos).
            await page.wait_for_load_state("domcontentloaded", timeout=90_000)
            await page.wait_for_timeout(2_500)
            logger.info("TradingView: sign-in flow finished; loading chart")
        except CaptureError:
            raise
        except Exception as exc:
            raise CaptureError(
                "TradingView login failed (credenciais, captcha ou 2FA). Detalhe: "
                f"{exc!s}. Com HEADLESS=false resolva desafios no navegador."
            ) from exc
