from abc import ABC, abstractmethod


class NotificationChannelInterface(ABC):
    @abstractmethod
    async def send(self, message: str, *, image_path: str | None = None) -> None:
        """Send message through this channel. Optional chart image (e.g. Telegram photo)."""
