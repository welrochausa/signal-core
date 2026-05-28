from __future__ import annotations

from domain.interfaces.analysis_repository import AnalysisRepositoryInterface


class AnalysisService:
    def __init__(self, repository: AnalysisRepositoryInterface) -> None:
        self._repository = repository

    async def get_recent(self, symbol: str, limit: int = 10) -> list[dict]:
        return await self._repository.find_by_symbol(symbol, limit=limit)
