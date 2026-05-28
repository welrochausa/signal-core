# v6 — Application Layer: Use Cases & Services

**Goal:** Build the orchestration layer. Use cases coordinate domain interfaces. Services provide reusable helpers. No concrete infrastructure class is imported here.

**Depends on:** v1, v2, v3, v4, v5 (all interfaces)

---

## 6.1 Domain Exceptions

### `domain/exceptions.py`

```python
class ChartBotError(Exception):
    """Base exception for all chart-bot errors."""

class CaptureError(ChartBotError): ...
class AiProcessorError(ChartBotError): ...
class RepositoryError(ChartBotError): ...
class NotificationError(ChartBotError): ...
class ChannelNotFoundError(ChartBotError): ...
class StrategyNotFoundError(ChartBotError): ...
```

---

## 6.2 Notification Service

### `application/services/notification_service.py`

```python
from domain.interfaces.notification_channel import NotificationChannelInterface
from domain.exceptions import ChannelNotFoundError, NotificationError
import logging

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self, channels: dict[str, NotificationChannelInterface]) -> None:
        self._channels = channels

    async def send(self, channels: list[str], message: str) -> None:
        for name in channels:
            if name not in self._channels:
                raise ChannelNotFoundError(f"Channel '{name}' is not registered.")
            try:
                await self._channels[name].send(message)
                logger.info("Notification sent", extra={"channel": name})
            except Exception as exc:
                logger.error("Notification failed", extra={"channel": name, "error": str(exc)})
                raise NotificationError(f"Failed to send via {name}") from exc
```

---

## 6.3 Analysis Service

### `application/services/analysis_service.py`

```python
from domain.interfaces.analysis_repository import AnalysisRepositoryInterface

class AnalysisService:
    def __init__(self, repository: AnalysisRepositoryInterface) -> None:
        self._repository = repository

    async def get_recent(self, symbol: str, limit: int = 10) -> list[dict]:
        return await self._repository.find_by_symbol(symbol, limit=limit)
```

---

## 6.4 RunAnalysis Use Case

### `application/use_cases/run_analysis.py`

The main pipeline: capture → prompt → AI → save → notify.

```python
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

        # Ensure symbol/timeframe from config override whatever AI returned
        analysis["symbol"] = symbol
        analysis["timeframe"] = timeframe
        analysis["strategy"] = self._strategy.name

        await self._repository.save(analysis)
        logger.info("Analysis saved", extra={"symbol": symbol, "decision": analysis.get("decision")})

        message = self._strategy.format_message(analysis)
        await self._notification_service.send(channels=channels, message=message)

        return analysis
```

---

## 6.5 SendSignal Use Case

### `application/use_cases/send_signal.py`

Re-send an already-saved analysis (e.g. retry after a failed notification).

```python
from application.services.analysis_service import AnalysisService
from application.services.notification_service import NotificationService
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
            raise ValueError(f"No saved analysis found for {symbol}")
        analysis = records[0]
        message = self._strategy.format_message(analysis)
        await self._notification_service.send(channels=channels, message=message)
```

---

## 6.6 SaveAnalysis Use Case

### `application/use_cases/save_analysis.py`

```python
from domain.interfaces.analysis_repository import AnalysisRepositoryInterface

class SaveAnalysisUseCase:
    def __init__(self, repository: AnalysisRepositoryInterface) -> None:
        self._repository = repository

    async def execute(self, data: dict) -> None:
        await self._repository.save(data)
```

---

## Acceptance Criteria

- [ ] `RunAnalysisUseCase.execute()` returns the final analysis dict.
- [ ] `symbol`, `timeframe`, and `strategy` keys in the analysis dict are always set from config, not from AI.
- [ ] `NotificationService.send()` raises `ChannelNotFoundError` for unknown channel names.
- [ ] `NotificationService` logs each successful send at INFO level.
- [ ] No concrete infrastructure class is imported inside `application/`.
- [ ] All use case `execute()` methods are `async`.
