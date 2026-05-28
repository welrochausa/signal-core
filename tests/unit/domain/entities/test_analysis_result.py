from datetime import datetime, timezone
from domain.entities.analysis_result import AnalysisResult


def make_result(**kwargs) -> AnalysisResult:
    defaults = dict(
        symbol="WINM26",
        timeframe="5m",
        strategy="priceAction",
        trend="bullish",
        decision="buy",
        confidence=80,
        reason="test",
        risk_level="medium",
        created_at=datetime.now(timezone.utc),
    )
    return AnalysisResult(**{**defaults, **kwargs})


def test_to_dict_uses_camel_case():
    result = make_result(entry_price=125000.0, stop_loss=124500.0)
    d = result.to_dict()

    assert "entryPrice" in d
    assert "stopLoss" in d
    assert "riskLevel" in d
    assert "createdAt" in d
    assert "entry_price" not in d
    assert "stop_loss" not in d


def test_to_dict_values_match():
    result = make_result(entry_price=125000.0, stop_loss=124500.0)
    d = result.to_dict()

    assert d["symbol"] == "WINM26"
    assert d["entryPrice"] == 125000.0
    assert d["stopLoss"] == 124500.0
    assert d["confidence"] == 80


def test_to_dict_none_fields():
    result = make_result()
    d = result.to_dict()

    assert d["entryPrice"] is None
    assert d["stopLoss"] is None
    assert d["takeProfit1"] is None


def test_frozen_dataclass_immutable():
    result = make_result()
    try:
        result.symbol = "changed"  # type: ignore
        assert False, "Should have raised FrozenInstanceError"
    except Exception:
        pass
