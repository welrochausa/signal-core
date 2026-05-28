import pytest
from datetime import datetime, timezone


@pytest.fixture
def sample_analysis() -> dict:
    return {
        "symbol": "WINM26",
        "timeframe": "5m",
        "strategy": "priceAction",
        "trend": "bullish",
        "decision": "buy",
        "entryPrice": 125000.0,
        "stopLoss": 124500.0,
        "takeProfit1": 125500.0,
        "takeProfit2": 126000.0,
        "takeProfit3": 126500.0,
        "confidence": 80,
        "reason": "Strong breakout above resistance.",
        "riskLevel": "medium",
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }
