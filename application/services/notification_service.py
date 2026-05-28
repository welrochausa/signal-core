from __future__ import annotations
import logging

from domain.interfaces.notification_channel import NotificationChannelInterface
from domain.exceptions import ChannelNotFoundError, NotificationError

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, channels: dict[str, NotificationChannelInterface]) -> None:
        self._channels = channels

    async def send(
        self,
        channels: list[str],
        message: str,
        *,
        image_path: str | None = None,
    ) -> None:
        for name in channels:
            if name not in self._channels:
                raise ChannelNotFoundError(f"Channel '{name}' is not registered.")
            try:
                await self._channels[name].send(message, image_path=image_path)
                logger.info("Notification sent", extra={"channel": name})
            except ChannelNotFoundError:
                raise
            except NotificationError:
                raise
            except Exception as exc:
                logger.error("Notification failed", extra={"channel": name, "error": str(exc)})
                raise NotificationError(f"Failed to send via {name}") from exc
