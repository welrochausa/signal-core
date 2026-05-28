from abc import ABC, abstractmethod


class AnalysisRepositoryInterface(ABC):
    @abstractmethod
    async def save(self, data: dict) -> None: ...

    @abstractmethod
    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]: ...
