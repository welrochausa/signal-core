from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AnalysisResult:
    symbol: str
    timeframe: str
    strategy: str
    trend: str
    decision: str
    confidence: int
    reason: str
    risk_level: str
    created_at: datetime
    entry_price: float | None = None
    stop_loss: float | None = None
    take_profit1: float | None = None
    take_profit2: float | None = None
    take_profit3: float | None = None

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "strategy": self.strategy,
            "trend": self.trend,
            "decision": self.decision,
            "entryPrice": self.entry_price,
            "stopLoss": self.stop_loss,
            "takeProfit1": self.take_profit1,
            "takeProfit2": self.take_profit2,
            "takeProfit3": self.take_profit3,
            "confidence": self.confidence,
            "reason": self.reason,
            "riskLevel": self.risk_level,
            "createdAt": self.created_at.isoformat(),
        }
