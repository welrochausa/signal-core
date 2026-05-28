from __future__ import annotations
import json
import logging

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from domain.interfaces.analysis_repository import AnalysisRepositoryInterface
from domain.exceptions import RepositoryError

logger = logging.getLogger(__name__)


class SqlAnalysisRepository(AnalysisRepositoryInterface):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, data: dict) -> None:
        try:
            await self._session.execute(
                text("""
                    INSERT INTO analyses
                      (symbol, timeframe, strategy, trend, decision,
                       entry_price, stop_loss, take_profit1, take_profit2, take_profit3,
                       confidence, reason, risk_level, created_at, raw_json)
                    VALUES
                      (:symbol, :timeframe, :strategy, :trend, :decision,
                       :entryPrice, :stopLoss, :takeProfit1, :takeProfit2, :takeProfit3,
                       :confidence, :reason, :riskLevel, :createdAt, :raw)
                """),
                {**data, "raw": json.dumps(data)},
            )
            await self._session.commit()
        except Exception as exc:
            await self._session.rollback()
            logger.error("SQL save failed", extra={"error": str(exc)})
            raise RepositoryError("Failed to save analysis to SQL database") from exc

    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]:
        try:
            result = await self._session.execute(
                text(
                    "SELECT raw_json FROM analyses "
                    "WHERE symbol = :symbol ORDER BY created_at DESC LIMIT :limit"
                ),
                {"symbol": symbol, "limit": limit},
            )
            return [json.loads(row.raw_json) for row in result]
        except Exception as exc:
            logger.error(
                "SQL query failed",
                extra={"symbol": symbol, "error": str(exc)},
            )
            raise RepositoryError(f"Failed to query analyses for {symbol}") from exc
