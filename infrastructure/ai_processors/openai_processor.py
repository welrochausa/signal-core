from __future__ import annotations
import base64
import json
import logging
from pathlib import Path

from openai import AsyncOpenAI

from domain.interfaces.ai_processor import AiProcessorInterface
from domain.exceptions import AiProcessorError

logger = logging.getLogger(__name__)


class OpenAiProcessor(AiProcessorInterface):
    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def analyze(self, prompt: str, image_path: str) -> dict:
        try:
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
        except json.JSONDecodeError as exc:
            raise AiProcessorError("OpenAI returned invalid JSON") from exc
        except OSError as exc:
            raise AiProcessorError(f"Cannot read image: {exc}") from exc
        except Exception as exc:
            logger.error("OpenAI analysis failed", extra={"error": str(exc)})
            raise AiProcessorError("OpenAI processor error") from exc
