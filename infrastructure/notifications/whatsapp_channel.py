from __future__ import annotations
import logging

from twilio.rest import Client

from domain.interfaces.notification_channel import NotificationChannelInterface
from domain.exceptions import NotificationError

logger = logging.getLogger(__name__)


class WhatsappChannel(NotificationChannelInterface):
    def __init__(
        self, account_sid: str, auth_token: str, from_number: str, to_number: str
    ) -> None:
        self._client = Client(account_sid, auth_token)
        self._from = f"whatsapp:{from_number}"
        self._to = f"whatsapp:{to_number}"

    async def send(self, message: str, *, image_path: str | None = None) -> None:
        try:
            self._client.messages.create(
                body=message,
                from_=self._from,
                to=self._to,
            )
        except Exception as exc:
            logger.error("WhatsApp send failed", extra={"error": str(exc)})
            raise NotificationError("Failed to send WhatsApp message") from exc
