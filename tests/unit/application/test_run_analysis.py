import pytest
from unittest.mock import AsyncMock, MagicMock
from application.use_cases.run_analysis import RunAnalysisUseCase
from domain.entities.chart_snapshot import ChartSnapshot


def make_use_case(sample_analysis):
    snapshot = ChartSnapshot(
        symbol="WINM26", timeframe="5m", source="tradingView", image_path="/tmp/test.png"
    )

    chart_capture = AsyncMock()
    chart_capture.capture.return_value = snapshot

    ai_processor = AsyncMock()
    ai_processor.analyze.return_value = {**sample_analysis}

    repository = AsyncMock()
    notification_service = AsyncMock()

    strategy = MagicMock()
    strategy.name = "priceAction"
    strategy.get_prompt.return_value = "analyze this chart"
    strategy.format_message.return_value = "📊 Signal message"

    use_case = RunAnalysisUseCase(
        chart_capture=chart_capture,
        ai_processor=ai_processor,
        repository=repository,
        notification_service=notification_service,
        strategy=strategy,
    )
    return use_case, chart_capture, ai_processor, repository, notification_service


@pytest.mark.asyncio
async def test_execute_calls_all_collaborators(sample_analysis):
    use_case, chart_capture, ai_processor, repository, notification_service = make_use_case(sample_analysis)

    result = await use_case.execute("WINM26", "5m", ["telegram"])

    chart_capture.capture.assert_awaited_once_with("WINM26", "5m")
    ai_processor.analyze.assert_awaited_once()
    repository.save.assert_awaited_once()
    notification_service.send.assert_awaited_once_with(
        channels=["telegram"],
        message="📊 Signal message",
        image_path="/tmp/test.png",
    )


@pytest.mark.asyncio
async def test_execute_overrides_ai_symbol_and_strategy(sample_analysis):
    use_case, *_ = make_use_case(sample_analysis)
    result = await use_case.execute("WINM26", "5m", ["telegram"])

    assert result["symbol"] == "WINM26"
    assert result["timeframe"] == "5m"
    assert result["strategy"] == "priceAction"


@pytest.mark.asyncio
async def test_execute_returns_analysis_dict(sample_analysis):
    use_case, *_ = make_use_case(sample_analysis)
    result = await use_case.execute("WINM26", "5m", ["telegram"])

    assert isinstance(result, dict)
    assert "decision" in result
