import pytest
from infrastructure.ai_processors.mock_processor import MockProcessor


@pytest.mark.asyncio
async def test_returns_complete_dict():
    processor = MockProcessor()
    result = await processor.analyze("any prompt", "/fake/path.png")

    required_keys = {
        "symbol", "timeframe", "strategy", "trend", "decision",
        "entryPrice", "stopLoss", "takeProfit1", "takeProfit2", "takeProfit3",
        "confidence", "reason", "riskLevel", "createdAt",
    }
    assert required_keys.issubset(result.keys())


@pytest.mark.asyncio
async def test_random_demo_values_are_schema_like():
    processor = MockProcessor()
    result = await processor.analyze("prompt", "/fake/path.png")

    assert result["decision"] in ("wait", "buy", "sell")
    assert result["trend"] in ("bullish", "bearish", "neutral")
    assert result["riskLevel"] in ("low", "medium", "high")
    assert 38 <= result["confidence"] <= 97
    assert "Mock trade exemplar" in result["reason"]
    if result["decision"] == "wait":
        assert result["entryPrice"] is None
        assert result["stopLoss"] is None
    else:
        assert isinstance(result["entryPrice"], float)
        assert isinstance(result["stopLoss"], float)
        assert result["takeProfit1"] is not None
