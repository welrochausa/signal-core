from abc import ABC, abstractmethod


class AiProcessorInterface(ABC):
    @abstractmethod
    async def analyze(self, prompt: str, image_path: str) -> dict:
        """Send prompt + image to AI, return structured analysis dict."""
