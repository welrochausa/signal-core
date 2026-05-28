from __future__ import annotations
import asyncio

import typer

from app.chart_source_guards import missing_tradingview_credentials_message
from app.config import config
from app.logging import setup_logging

setup_logging(level=config.LOG_LEVEL)

app = typer.Typer(
    name="chart-bot",
    help="AI-powered trading signal generator.",
    add_completion=False,
    no_args_is_help=True,
)


@app.command("run")
def run(
    strategy: str = typer.Option(..., help="priceAction | ema | scalping"),
    processor: str = typer.Option(..., help="openAi | claude | mock"),
    channels: str = typer.Option(..., help="Comma-separated: telegram,whatsapp,sms,email"),
    source: str = typer.Option("tradingView", help="tradingView | investing | mock"),
    symbol: str = typer.Option(..., help="Ticker symbol, e.g. WINM26"),
    timeframe: str = typer.Option("5m", help="1m | 5m | 15m | 1h | 4h | 1d"),
    repository: str = typer.Option("", help="Override repository: mongodb | json"),
    keep_browser: bool = typer.Option(
        False,
        "--keep-browser",
        help="tradingView only: do not close Chromium after capture (default run closes the tab).",
    ),
) -> None:
    from app.container import CHART_CAPTURES, build_use_case
    from domain.exceptions import ChartBotError
    from infrastructure.chart_capture.trading_view_capture import TradingViewCapture

    channel_list = [c.strip() for c in channels.split(",")]
    repo = repository or config.DEFAULT_REPOSITORY

    tv_msg = missing_tradingview_credentials_message(source)
    if tv_msg:
        typer.echo(f"❌  {tv_msg}", err=True)
        raise typer.Exit(code=1)

    tv_cap: TradingViewCapture | None = None
    leave_browser_open = (
        keep_browser and source == "tradingView" and not config.HEADLESS
    )
    if leave_browser_open:
        cap = CHART_CAPTURES.get("tradingView")
        if isinstance(cap, TradingViewCapture):
            tv_cap = cap
            tv_cap.set_keep_browser_open(True)
    elif keep_browser and source == "tradingView" and config.HEADLESS:
        typer.echo(
            "Note: --keep-browser is ignored while HEADLESS=true. "
            "Set HEADLESS=false in .env to keep Chromium open after capture.",
            err=True,
        )
    elif keep_browser and source != "tradingView":
        typer.echo("Note: --keep-browser only applies when source is tradingView; ignored.", err=True)

    async def _cleanup_run_tv() -> None:
        if tv_cap is None:
            return
        tv_cap.set_keep_browser_open(False)

    try:
        use_case = build_use_case(
            strategy=strategy,
            processor=processor,
            source=source,
            repository=repo,
        )
        result = asyncio.run(
            use_case.execute(symbol=symbol, timeframe=timeframe, channels=channel_list)
        )
        typer.echo(
            f"\n✅  Analysis complete\n"
            f"   Symbol:     {result.get('symbol')}\n"
            f"   Decision:   {result.get('decision')}\n"
            f"   Confidence: {result.get('confidence')}%\n"
            f"   Reason:     {result.get('reason')}\n"
        )
    except ChartBotError as exc:
        typer.echo(f"❌  {exc}", err=True)
        raise typer.Exit(code=1)
    except KeyboardInterrupt:
        if tv_cap is not None:
            try:

                async def _shutdown() -> None:
                    tv_cap.set_keep_browser_open(False)
                    await tv_cap.close_persistent_browser()

                asyncio.run(_shutdown())
            except Exception:
                pass
        raise
    except Exception as exc:
        typer.echo(f"❌  Unexpected error: {exc}", err=True)
        raise typer.Exit(code=1)
    finally:
        if tv_cap is not None:
            try:
                asyncio.run(_cleanup_run_tv())
            except Exception:
                pass


@app.command("schedule")
def schedule(
    strategy: str = typer.Option(..., help="priceAction | ema | scalping"),
    processor: str = typer.Option(..., help="openAi | claude | mock"),
    channels: str = typer.Option(..., help="Comma-separated: telegram,whatsapp,sms,email"),
    source: str = typer.Option("tradingView", help="tradingView | investing | mock"),
    symbol: str = typer.Option(..., help="Ticker symbol, e.g. WINM26"),
    timeframe: str = typer.Option("5m", help="1m | 5m | 15m | 1h | 4h | 1d"),
    interval: str = typer.Option(
        ...,
        help="Clock-aligned from midnight: 1m|2m|5m|10m|15m|30m|1h|4h|1d",
    ),
    repository: str = typer.Option("", help="Override repository: mongodb | json"),
) -> None:
    """Run analysis repeatedly at wall-clock-aligned intervals (Ctrl+C to stop)."""
    from application.services.scheduler_service import parse_interval, run_on_interval
    from domain.exceptions import ChartBotError

    try:
        parse_interval(interval)
    except ValueError as exc:
        typer.echo(f"❌  {exc}", err=True)
        raise typer.Exit(code=1)

    channel_list = [c.strip() for c in channels.split(",")]
    repo = repository or config.DEFAULT_REPOSITORY

    tv_msg = missing_tradingview_credentials_message(source)
    if tv_msg:
        typer.echo(f"❌  {tv_msg}", err=True)
        raise typer.Exit(code=1)

    async def _run() -> None:
        from app.container import CHART_CAPTURES, build_use_case
        from infrastructure.chart_capture.trading_view_capture import TradingViewCapture

        tv_cap: TradingViewCapture | None = None
        if source == "tradingView":
            cap = CHART_CAPTURES.get("tradingView")
            if isinstance(cap, TradingViewCapture):
                tv_cap = cap
                if not config.HEADLESS:
                    tv_cap.set_keep_browser_open(True)

        try:
            use_case = build_use_case(
                strategy=strategy,
                processor=processor,
                source=source,
                repository=repo,
            )
            await run_on_interval(
                use_case.execute,
                symbol=symbol,
                timeframe=timeframe,
                channels=channel_list,
                interval_key=interval,
                strategy_name=strategy,
            )
        finally:
            if tv_cap is not None:
                await tv_cap.close_persistent_browser()
                tv_cap.set_keep_browser_open(False)

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        typer.echo("\nScheduler stopped.", err=False)

        async def _shutdown_tradingview_browser() -> None:
            from app.container import CHART_CAPTURES
            from infrastructure.chart_capture.trading_view_capture import TradingViewCapture

            cap = CHART_CAPTURES.get("tradingView")
            if isinstance(cap, TradingViewCapture):
                await cap.close_persistent_browser()
                cap.set_keep_browser_open(False)

        try:
            asyncio.run(_shutdown_tradingview_browser())
        except Exception:
            pass
    except ChartBotError as exc:
        typer.echo(f"❌  {exc}", err=True)
        raise typer.Exit(code=1)
    except Exception as exc:
        typer.echo(f"❌  Unexpected error: {exc}", err=True)
        raise typer.Exit(code=1)


@app.command("resend")
def resend(
    symbol: str = typer.Option(..., help="Ticker symbol, e.g. WINM26"),
    strategy: str = typer.Option("priceAction", help="priceAction | ema | scalping"),
    channels: str = typer.Option(..., help="Comma-separated: telegram,whatsapp,sms,email"),
) -> None:
    """Re-send the last saved analysis for a symbol to the given channels."""
    from app.container import analysis_service, notification_service, STRATEGIES
    from domain.exceptions import ChartBotError

    channel_list = [c.strip() for c in channels.split(",")]

    async def _run() -> None:
        records = await analysis_service.get_recent(symbol, limit=1)
        if not records:
            typer.echo(f"❌  No saved analysis found for {symbol}", err=True)
            raise typer.Exit(code=1)
        strat = STRATEGIES.get(strategy)
        if not strat:
            typer.echo(f"❌  Unknown strategy: {strategy}", err=True)
            raise typer.Exit(code=1)
        message = strat.format_message(records[0])
        await notification_service.send(
            channels=channel_list,
            message=message,
            image_path=records[0].get("imagePath"),
        )
        typer.echo(f"✅  Signal resent for {symbol} → {', '.join(channel_list)}")

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        typer.echo("\nResend cancelled.", err=False)
    except ChartBotError as exc:
        typer.echo(f"❌  {exc}", err=True)
        raise typer.Exit(code=1)
    except Exception as exc:
        typer.echo(f"❌  Unexpected error: {exc}", err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
