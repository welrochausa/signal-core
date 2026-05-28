from __future__ import annotations

import random
from datetime import datetime, timezone

from domain.interfaces.ai_processor import AiProcessorInterface

_TRENDS = ("bullish", "bearish", "neutral")
_DECISIONS = ("wait", "buy", "sell")
_RISK_LEVELS = ("low", "medium", "high")


class MockProcessor(AiProcessorInterface):
    """Returns a valid analysis dict with random demo values (no real AI call)."""

    async def analyze(self, prompt: str, image_path: str) -> dict:
        decision = random.choice(_DECISIONS)
        trend = random.choice(_TRENDS)
        confidence = random.randint(38, 97)
        risk_level = random.choice(_RISK_LEVELS)

        entry_price = stop_loss = take_profit1 = take_profit2 = take_profit3 = None
        if decision != "wait":
            entry = round(random.uniform(118_000, 132_000), 2)
            swing = round(random.uniform(200, 900), 2)
            if decision == "buy":
                entry_price = entry
                stop_loss = round(entry - swing, 2)
                take_profit1 = round(entry + swing * 1.2, 2)
                take_profit2 = round(entry + swing * 2.0, 2)
                take_profit3 = round(entry + swing * 3.2, 2)
            else:
                entry_price = entry
                stop_loss = round(entry + swing, 2)
                take_profit1 = round(entry - swing * 1.2, 2)
                take_profit2 = round(entry - swing * 2.0, 2)
                take_profit3 = round(entry - swing * 3.2, 2)

        reason = (
            f"Mock trade exemplar ({decision.upper()}): {trend} context, "
            f"{confidence}% confidence — random demo output, not real AI."
        )

        return {
            "symbol": "MOCK",
            "timeframe": "5m",
            "strategy": "mock",
            "trend": trend,
            "decision": decision,
            "entryPrice": entry_price,
            "stopLoss": stop_loss,
            "takeProfit1": take_profit1,
            "takeProfit2": take_profit2,
            "takeProfit3": take_profit3,
            "confidence": confidence,
            "reason": reason,
            "riskLevel": risk_level,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
