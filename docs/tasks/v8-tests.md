# v8 — Tests

**Goal:** Full unit and feature test coverage. Unit tests use mocks (no real APIs or DB). Feature tests run against real services via Docker Compose.

**Depends on:** v1–v7

---

## 8.1 Install Dependencies

```
pytest==8.*
pytest-asyncio==0.23.*
pytest-mock==3.*
httpx==0.27.*         # for future HTTP-based assertions
```

---

## 8.2 Test Tree

```
tests/
├── conftest.py
├── unit/
│   ├── domain/
│   │   ├── entities/
│   │   │   └── test_analysis_result.py
│   │   └── strategies/
│   │       └── test_price_action_strategy.py
│   ├── application/
│   │   ├── test_run_analysis.py
│   │   ├── test_notification_service.py
│   │   └── test_send_signal.py
│   └── infrastructure/
│       ├── test_openai_processor.py
│       ├── test_claude_processor.py
│       └── test_json_file_repository.py
└── feature/
    ├── test_full_pipeline_mock.py
    └── test_full_pipeline_mongodb.py
```

---

## 8.3 conftest.py

```python
import pytest
from datetime import datetime, timezone

@pytest.fixture
def sample_analysis() -> dict:
    return {
        "symbol": "WINM26",
        "timeframe": "5m",
        "strategy": "priceAction",
        "trend": "bullish",
        "decision": "buy",
        "entryPrice": 125000.0,
        "stopLoss": 124500.0,
        "takeProfit1": 125500.0,
        "takeProfit2": 126000.0,
        "takeProfit3": 126500.0,
        "confidence": 80,
        "reason": "Strong breakout above resistance.",
        "riskLevel": "medium",
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }
```

---

## 8.4 Unit: Domain Entities

### `tests/unit/domain/entities/test_analysis_result.py`

```python
import pytest
from datetime import datetime, timezone
from domain.entities.analysis_result import AnalysisResult

def test_to_dict_uses_camel_case():
    result = AnalysisResult(
        symbol="WINM26", timeframe="5m", strategy="priceAction",
        trend="bullish", decision="buy", confidence=80,
        reason="test", risk_level="medium",
        created_at=datetime.now(timezone.utc),
        entry_price=125000.0, stop_loss=124500.0,
    )
    d = result.to_dict()
    assert "entryPrice" in d
    assert "stopLoss" in d
    assert "riskLevel" in d
    assert "createdAt" in d
    assert d["entryPrice"] == 125000.0
```

---

## 8.5 Unit: RunAnalysis Use Case

### `tests/unit/application/test_run_analysis.py`

```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from application.use_cases.run_analysis import RunAnalysisUseCase
from domain.entities.chart_snapshot import ChartSnapshot

@pytest.mark.asyncio
async def test_execute_calls_all_steps(sample_analysis):
    snapshot = ChartSnapshot(symbol="WINM26", timeframe="5m",
                             source="tradingView", image_path="/tmp/test.png")

    chart_capture = AsyncMock()
    chart_capture.capture.return_value = snapshot

    ai_processor = AsyncMock()
    ai_processor.analyze.return_value = sample_analysis

    repository = AsyncMock()
    notification_service = AsyncMock()

    strategy = MagicMock()
    strategy.name = "priceAction"
    strategy.get_prompt.return_value = "analyze this"
    strategy.format_message.return_value = "Signal message"

    use_case = RunAnalysisUseCase(
        chart_capture=chart_capture,
        ai_processor=ai_processor,
        repository=repository,
        notification_service=notification_service,
        strategy=strategy,
    )

    result = await use_case.execute("WINM26", "5m", ["telegram"])

    chart_capture.capture.assert_awaited_once_with("WINM26", "5m")
    ai_processor.analyze.assert_awaited_once()
    repository.save.assert_awaited_once()
    notification_service.send.assert_awaited_once_with(channels=["telegram"], message="Signal message")
    assert result["symbol"] == "WINM26"
    assert result["strategy"] == "priceAction"
```

---

## 8.6 Unit: Notification Service

### `tests/unit/application/test_notification_service.py`

```python
import pytest
from unittest.mock import AsyncMock
from application.services.notification_service import NotificationService
from domain.exceptions import ChannelNotFoundError

@pytest.mark.asyncio
async def test_send_calls_correct_channel():
    telegram = AsyncMock()
    service = NotificationService({"telegram": telegram})
    await service.send(["telegram"], "hello")
    telegram.send.assert_awaited_once_with("hello")

@pytest.mark.asyncio
async def test_raises_for_unknown_channel():
    service = NotificationService({})
    with pytest.raises(ChannelNotFoundError):
        await service.send(["unknown"], "hello")
```

---

## 8.7 Unit: AI Processors

### `tests/unit/infrastructure/test_claude_processor.py`

```python
import pytest
from unittest.mock import AsyncMock, patch
from infrastructure.ai_processors.claude_processor import ClaudeProcessor

@pytest.mark.asyncio
async def test_strips_markdown_fences():
    raw_response = "```json\n{\"decision\": \"buy\"}\n```"
    processor = ClaudeProcessor(api_key="test")

    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=raw_response)]

    with patch.object(processor._client.messages, "create", new=AsyncMock(return_value=mock_message)):
        result = await processor.analyze("prompt", "/tmp/fake.png")

    assert result["decision"] == "buy"
```

---

## 8.8 Feature: Full Pipeline (Mock)

### `tests/feature/test_full_pipeline_mock.py`

Runs the full use case with `MockProcessor` and `JsonFileRepository` — no external services needed.

```python
import pytest
from application.use_cases.run_analysis import RunAnalysisUseCase
from application.services.notification_service import NotificationService
from infrastructure.ai_processors.mock_processor import MockProcessor
from infrastructure.repositories.json_file_repository import JsonFileRepository
from infrastructure.notifications.telegram_channel import TelegramChannel
from domain.strategies.price_action_strategy import PriceActionStrategy
from unittest.mock import AsyncMock, MagicMock
from domain.entities.chart_snapshot import ChartSnapshot

@pytest.mark.asyncio
async def test_full_pipeline_with_mock_processor(tmp_path):
    repo = JsonFileRepository(file_path=str(tmp_path / "analyses.json"))

    fake_channel = AsyncMock()
    notification_service = NotificationService({"telegram": fake_channel})

    fake_capture = AsyncMock()
    fake_capture.capture.return_value = ChartSnapshot(
        symbol="WINM26", timeframe="5m",
        source="mock", image_path=str(tmp_path / "chart.png"),
    )
    # create a dummy image file
    (tmp_path / "chart.png").write_bytes(b"\x89PNG")

    use_case = RunAnalysisUseCase(
        chart_capture=fake_capture,
        ai_processor=MockProcessor(),
        repository=repo,
        notification_service=notification_service,
        strategy=PriceActionStrategy(),
    )

    result = await use_case.execute("WINM26", "5m", ["telegram"])
    assert result["decision"] is not None
    fake_channel.send.assert_awaited_once()
```

---

## Acceptance Criteria

- [ ] `pytest tests/unit` passes with zero real API calls.
- [ ] `pytest tests/feature/test_full_pipeline_mock.py` passes without any running services.
- [ ] `RunAnalysisUseCase` test verifies all 4 collaborators are called.
- [ ] `NotificationService` test confirms `ChannelNotFoundError` is raised for unknowns.
- [ ] Coverage ≥ 80% for `application/` and `domain/` directories.
