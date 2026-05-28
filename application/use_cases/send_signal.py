from __future__ import annotations

from application.services.analysis_service import AnalysisService
from application.services.notification_service import NotificationService
from domain.exceptions import RepositoryError
from domain.strategies.base_strategy import BaseStrategy


class SendSignalUseCase:
    def __init__(
        self,
        analysis_service: AnalysisService,
        notification_service: NotificationService,
        strategy: BaseStrategy,
    ) -> None:
        self._analysis_service = analysis_service
        self._notification_service = notification_service
        self._strategy = strategy

    async def execute(self, symbol: str, channels: list[str]) -> None:
        records = await self._analysis_service.get_recent(symbol, limit=1)
        if not records:
            raise RepositoryError(f"No saved analysis found for {symbol}")
        analysis = records[0]
        message = self._strategy.format_message(analysis)
        await self._notification_service.send(
            channels=channels,
            message=message,
            image_path=analysis.get("imagePath"),
        )
