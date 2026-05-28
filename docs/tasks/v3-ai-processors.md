# v3 — AI Processors

**Goal:** Implement `AiProcessorInterface` for OpenAI, Claude, and a Mock. Each processor receives a prompt + image path and returns the standard analysis dict.

**Depends on:** v1 (interface)

---

## 3.1 Install Dependencies

```
openai==1.*
anthropic==0.26.*
```

---

## 3.2 OpenAI Processor

### `infrastructure/ai_processors/openai_processor.py`

```python
import base64, json
from pathlib import Path
from openai import AsyncOpenAI
from domain.interfaces.ai_processor import AiProcessorInterface

class OpenAiProcessor(AiProcessorInterface):
    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def analyze(self, prompt: str, image_path: str) -> dict:
        image_data = base64.b64encode(Path(image_path).read_bytes()).decode()
        response = await self._client.chat.completions.create(
            model=self._model,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}",
                                "detail": "high",
                            },
                        },
                    ],
                }
            ],
        )
        return json.loads(response.choices[0].message.content)
```

---

## 3.3 Claude Processor

### `infrastructure/ai_processors/claude_processor.py`

```python
import base64, json
from pathlib import Path
import anthropic
from domain.interfaces.ai_processor import AiProcessorInterface

class ClaudeProcessor(AiProcessorInterface):
    def __init__(self, api_key: str, model: str = "claude-opus-4-5") -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    async def analyze(self, prompt: str, image_path: str) -> dict:
        image_data = base64.b64encode(Path(image_path).read_bytes()).decode()
        message = await self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_data,
                            },
                        },
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
        )
        raw = message.content[0].text
        # Claude may wrap JSON in markdown code fences — strip them
        raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(raw)
```

---

## 3.4 Mock Processor

### `infrastructure/ai_processors/mock_processor.py`

Used in unit tests and local development runs without API keys.

```python
from datetime import datetime, timezone
from domain.interfaces.ai_processor import AiProcessorInterface

class MockProcessor(AiProcessorInterface):
    async def analyze(self, prompt: str, image_path: str) -> dict:
        return {
            "symbol": "MOCK",
            "timeframe": "5m",
            "strategy": "mock",
            "trend": "bullish",
            "decision": "wait",
            "entryPrice": None,
            "stopLoss": None,
            "takeProfit1": None,
            "takeProfit2": None,
            "takeProfit3": None,
            "confidence": 50,
            "reason": "Mock analysis — no real AI call.",
            "riskLevel": "low",
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
```

---

## 3.5 Processor Registration Map

```python
AI_PROCESSORS: dict[str, AiProcessorInterface] = {
    "openAi":  OpenAiProcessor(api_key=config.OPENAI_API_KEY),
    "claude":  ClaudeProcessor(api_key=config.ANTHROPIC_API_KEY),
    "mock":    MockProcessor(),
}
```

---

## Acceptance Criteria

- [ ] `OpenAiProcessor.analyze()` returns a dict with at minimum: `symbol`, `decision`, `confidence`.
- [ ] `ClaudeProcessor` strips markdown fences before JSON parsing.
- [ ] `MockProcessor` returns a complete dict without making any network call.
- [ ] All `analyze()` methods are `async`.
- [ ] If JSON parsing fails, the processor raises `AiProcessorError` (define in `domain/exceptions.py`).
- [ ] No hard-coded API keys — credentials come from config only.
