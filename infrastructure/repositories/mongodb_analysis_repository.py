from __future__ import annotations
import logging

from motor.motor_asyncio import AsyncIOMotorCollection

from domain.interfaces.analysis_repository import AnalysisRepositoryInterface
from domain.exceptions import RepositoryError

logger = logging.getLogger(__name__)


class MongodbAnalysisRepository(AnalysisRepositoryInterface):
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self._collection = collection

    async def save(self, data: dict) -> None:
        try:
            await self._collection.insert_one({**data})
        except Exception as exc:
            logger.error("MongoDB save failed", extra={"error": str(exc)})
            raise RepositoryError("Failed to save analysis to MongoDB") from exc

    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]:
        try:
            cursor = self._collection.find(
                {"symbol": symbol},
                sort=[("createdAt", -1)],
                limit=limit,
            )
            results = await cursor.to_list(length=limit)
            for doc in results:
                doc.pop("_id", None)
            return results
        except Exception as exc:
            logger.error(
                "MongoDB query failed",
                extra={"symbol": symbol, "error": str(exc)},
            )
            raise RepositoryError(f"Failed to query analyses for {symbol}") from exc
