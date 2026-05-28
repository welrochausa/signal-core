import pytest
from unittest.mock import AsyncMock
from pathlib import Path

from application.use_cases.run_analysis import RunAnalysisUseCase
from application.services.notification_service import NotificationService
from infrastructure.ai_processors.mock_processor import MockProcessor
from infrastructure.repositories.json_file_repository import JsonFileRepository
from domain.strategies.price_action_strategy import PriceActionStrategy
from domain.entities.chart_snapshot import ChartSnapshot


@pytest.mark.asyncio
async def test_full_pipeline_with_mock_processor(tmp_path):
    repo = JsonFileRepository(file_path=str(tmp_path / "analyses.json"))

    fake_channel = AsyncMock()
    notification_service = NotificationService({"telegram": fake_channel})

    chart_png = tmp_path / "chart.png"
    chart_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

    fake_capture = AsyncMock()
    fake_capture.capture.return_value = ChartSnapshot(
        symbol="WINM26",
        timeframe="5m",
        source="mock",
        image_path=str(chart_png),
    )

    strategy = PriceActionStrategy()

    use_case = RunAnalysisUseCase(
        chart_capture=fake_capture,
        ai_processor=MockProcessor(),
        repository=repo,
        notification_service=notification_service,
        strategy=strategy,
    )

    from unittest.mock import mock_open, patch
    with patch("builtins.open", mock_open(read_data="analyze this chart")):
        result = await use_case.execute("WINM26", "5m", ["telegram"])

    assert result["symbol"] == "WINM26"
    assert result["strategy"] == "priceAction"
    assert result["decision"] is not None
    assert isinstance(result["confidence"], int)

    fake_channel.send.assert_awaited_once()
    message_sent = fake_channel.send.call_args[0][0]
    assert "WINM26" in message_sent
    assert fake_channel.send.call_args.kwargs.get("image_path") == str(chart_png)

    saved = await repo.find_by_symbol("WINM26")
    assert len(saved) == 1
    assert saved[0]["symbol"] == "WINM26"
    assert saved[0].get("imagePath") == str(chart_png)
