from __future__ import annotations
import logging

from domain.interfaces.chart_capture import ChartCaptureInterface
from domain.interfaces.ai_processor import AiProcessorInterface
from domain.interfaces.analysis_repository import AnalysisRepositoryInterface
from domain.strategies.base_strategy import BaseStrategy
from application.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class RunAnalysisUseCase:
    def __init__(
        self,
        chart_capture: ChartCaptureInterface,
        ai_processor: AiProcessorInterface,
        repository: AnalysisRepositoryInterface,
        notification_service: NotificationService,
        strategy: BaseStrategy,
    ) -> None:
        self._chart_capture = chart_capture
        self._ai_processor = ai_processor
        self._repository = repository
        self._notification_service = notification_service
        self._strategy = strategy

    async def execute(
        self,
        symbol: str,
        timeframe: str,
        channels: list[str],
    ) -> dict:
        logger.info("Starting analysis", extra={"symbol": symbol, "timeframe": timeframe})

        snapshot = await self._chart_capture.capture(symbol, timeframe)
        prompt = self._strategy.get_prompt()
        analysis = await self._ai_processor.analyze(prompt=prompt, image_path=snapshot.image_path)

        analysis["symbol"] = symbol
        analysis["timeframe"] = timeframe
        analysis["strategy"] = self._strategy.name
        analysis["imagePath"] = snapshot.image_path

        await self._repository.save(analysis)
        logger.info("Analysis saved", extra={"symbol": symbol, "decision": analysis.get("decision")})

        message = self._strategy.format_message(analysis)
        await self._notification_service.send(
            channels=channels,
            message=message,
            image_path=snapshot.image_path,
        )

        return analysis
