# v1 — Foundation: Project Scaffold + Domain Layer

**Goal:** Create the full project skeleton, all domain entities, all domain interfaces, and the base strategy class. No external dependencies — pure Python.

---

## 1.1 Project Scaffold

Create the full directory tree:

```
chart-bot/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── container.py
│   └── config.py
├── domain/
│   ├── __init__.py
│   ├── entities/
│   │   ├── __init__.py
│   │   ├── analysis_result.py
│   │   ├── chart_snapshot.py
│   │   ├── trade_signal.py
│   │   └── strategy_config.py
│   ├── interfaces/
│   │   ├── __init__.py
│   │   ├── chart_capture.py
│   │   ├── ai_processor.py
│   │   ├── analysis_repository.py
│   │   └── notification_channel.py
│   └── strategies/
│       ├── __init__.py
│       ├── base_strategy.py
│       ├── price_action_strategy.py
│       ├── ema_strategy.py
│       └── scalping_strategy.py
├── infrastructure/            # empty __init__.py files only
├── application/               # empty __init__.py files only
├── prompts/
│   ├── price_action_prompt.txt
│   ├── ema_prompt.txt
│   └── scalping_prompt.txt
├── storage/
│   └── screenshots/.gitkeep
├── tests/
│   ├── unit/
│   └── feature/
├── requirements.txt
├── .env.example
└── README.md
```

---

## 1.2 Domain Entities

### `domain/entities/analysis_result.py`

```python
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class AnalysisResult:
    symbol: str
    timeframe: str
    strategy: str
    trend: str                    # "bullish" | "bearish" | "sideways"
    decision: str                 # "buy" | "sell" | "wait"
    confidence: int               # 0–100
    reason: str
    risk_level: str               # "low" | "medium" | "high"
    created_at: datetime
    entry_price: float | None = None
    stop_loss: float | None = None
    take_profit1: float | None = None
    take_profit2: float | None = None
    take_profit3: float | None = None

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "strategy": self.strategy,
            "trend": self.trend,
            "decision": self.decision,
            "entryPrice": self.entry_price,
            "stopLoss": self.stop_loss,
            "takeProfit1": self.take_profit1,
            "takeProfit2": self.take_profit2,
            "takeProfit3": self.take_profit3,
            "confidence": self.confidence,
            "reason": self.reason,
            "riskLevel": self.risk_level,
            "createdAt": self.created_at.isoformat(),
        }
```

### `domain/entities/chart_snapshot.py`

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class ChartSnapshot:
    symbol: str
    timeframe: str
    source: str          # "tradingView" | "investing" | "custom"
    image_path: str
```

### `domain/entities/trade_signal.py`

```python
from dataclasses import dataclass
from datetime import datetime
from domain.entities.analysis_result import AnalysisResult

@dataclass(frozen=True)
class TradeSignal:
    analysis: AnalysisResult
    channels: list[str]
    sent_at: datetime | None = None
    delivered: bool = False
```

### `domain/entities/strategy_config.py`

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class StrategyConfig:
    strategy: str          # "priceAction" | "ema" | "scalping"
    processor: str         # "openAi" | "claude" | "mock"
    channels: list[str]    # ["telegram", "whatsapp"]
    source: str            # "tradingView" | "investing"
    symbol: str            # "WINM26"
    timeframe: str         # "5m"
    market: str            # "B3"
    asset_type: str        # "future" | "stock" | "forex"
    risk_profile: str      # "conservative" | "moderate" | "aggressive"
    max_daily_loss: float
    trade_size: int
```

---

## 1.3 Domain Interfaces

### `domain/interfaces/chart_capture.py`

```python
from abc import ABC, abstractmethod
from domain.entities.chart_snapshot import ChartSnapshot

class ChartCaptureInterface(ABC):
    @abstractmethod
    async def capture(self, symbol: str, timeframe: str) -> ChartSnapshot:
        """Capture chart and return a ChartSnapshot with the local image path."""
```

### `domain/interfaces/ai_processor.py`

```python
from abc import ABC, abstractmethod

class AiProcessorInterface(ABC):
    @abstractmethod
    async def analyze(self, prompt: str, image_path: str) -> dict:
        """Send prompt + image to AI, return structured analysis dict."""
```

### `domain/interfaces/analysis_repository.py`

```python
from abc import ABC, abstractmethod

class AnalysisRepositoryInterface(ABC):
    @abstractmethod
    async def save(self, data: dict) -> None: ...

    @abstractmethod
    async def find_by_symbol(self, symbol: str, limit: int = 10) -> list[dict]: ...
```

### `domain/interfaces/notification_channel.py`

```python
from abc import ABC, abstractmethod

class NotificationChannelInterface(ABC):
    @abstractmethod
    async def send(self, message: str) -> None:
        """Send message through this channel."""
```

---

## 1.4 Base Strategy

### `domain/strategies/base_strategy.py`

```python
from abc import ABC, abstractmethod

class BaseStrategy(ABC):
    name: str  # must match CLI --strategy value

    @abstractmethod
    def get_prompt(self) -> str:
        """Load and return the full prompt text for this strategy."""

    @abstractmethod
    def format_message(self, analysis: dict) -> str:
        """Format analysis dict into a human-readable alert message."""
```

---

## 1.5 Concrete Strategies

### `domain/strategies/price_action_strategy.py`

```python
from domain.strategies.base_strategy import BaseStrategy

class PriceActionStrategy(BaseStrategy):
    name = "priceAction"

    def get_prompt(self) -> str:
        with open("prompts/price_action_prompt.txt", "r") as f:
            return f.read()

    def format_message(self, analysis: dict) -> str:
        return (
            f"📊 *{analysis.get('symbol')} · {analysis.get('timeframe')}*\n"
            f"Strategy: {analysis.get('strategy')}\n"
            f"Trend: {analysis.get('trend')}  |  Decision: *{analysis.get('decision')}*\n\n"
            f"Entry:  {analysis.get('entryPrice')}\n"
            f"Stop:   {analysis.get('stopLoss')}\n"
            f"TP1:    {analysis.get('takeProfit1')}\n"
            f"TP2:    {analysis.get('takeProfit2')}\n"
            f"TP3:    {analysis.get('takeProfit3')}\n\n"
            f"Confidence: {analysis.get('confidence')}%\n"
            f"Reason: {analysis.get('reason')}"
        )
```

Implement `EmaStrategy` and `ScalpingStrategy` following the same pattern, pointing to their respective prompt files.

---

## 1.6 Prompt Files (stubs)

`prompts/price_action_prompt.txt` — instruct the AI to analyze the chart image and respond **only** with a valid JSON object matching the schema below. Never add prose outside the JSON.

```
You are a professional trading analyst. Analyze the chart image provided.
Respond ONLY with a valid JSON object using exactly these keys:
symbol, timeframe, strategy, trend, decision, entryPrice, stopLoss,
takeProfit1, takeProfit2, takeProfit3, confidence, reason, riskLevel, createdAt.
Values must be in English. createdAt must be ISO 8601 UTC.
```

---

## Acceptance Criteria

- [ ] All `__init__.py` files present (no implicit namespace packages).
- [ ] `AnalysisResult.to_dict()` produces camelCase keys.
- [ ] All interfaces raise `NotImplementedError` on direct instantiation (ABC enforced).
- [ ] `PriceActionStrategy.format_message()` returns a non-empty string when given a complete analysis dict.
- [ ] No imports from `infrastructure` or `application` inside `domain/`.
- [ ] `requirements.txt` exists (can be empty at this stage).
