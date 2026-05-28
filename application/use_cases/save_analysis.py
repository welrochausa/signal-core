from __future__ import annotations

from domain.interfaces.analysis_repository import AnalysisRepositoryInterface


class SaveAnalysisUseCase:
    def __init__(self, repository: AnalysisRepositoryInterface) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> None:
        await self._repository.save(data)
