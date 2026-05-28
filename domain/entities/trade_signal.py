from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from domain.entities.analysis_result import AnalysisResult


@dataclass(frozen=True)
class TradeSignal:
    analysis: AnalysisResult
    channels: list[str]
    sent_at: datetime | None = None
    delivered: bool = False
