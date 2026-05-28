from __future__ import annotations
import base64
import json
import logging
from pathlib import Path

import anthropic

from domain.interfaces.ai_processor import AiProcessorInterface
from domain.exceptions import AiProcessorError

logger = logging.getLogger(__name__)


class ClaudeProcessor(AiProcessorInterface):
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022") -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model

    async def analyze(self, prompt: str, image_path: str) -> dict:
        try:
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
            raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AiProcessorError("Claude returned invalid JSON") from exc
        except OSError as exc:
            raise AiProcessorError(f"Cannot read image: {exc}") from exc
        except Exception as exc:
            logger.error("Claude analysis failed", extra={"error": str(exc)})
            raise AiProcessorError("Claude processor error") from exc
