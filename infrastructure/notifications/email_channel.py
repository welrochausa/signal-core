from __future__ import annotations
import logging

import sendgrid
from sendgrid.helpers.mail import Mail

from domain.interfaces.notification_channel import NotificationChannelInterface
from domain.exceptions import NotificationError

logger = logging.getLogger(__name__)


class EmailChannel(NotificationChannelInterface):
    def __init__(self, api_key: str, from_email: str, to_email: str) -> None:
        self._sg = sendgrid.SendGridAPIClient(api_key=api_key)
        self._from = from_email
        self._to = to_email

    async def send(self, message: str, *, image_path: str | None = None) -> None:
        try:
            mail = Mail(
                from_email=self._from,
                to_emails=self._to,
                subject="Chart-Bot Signal",
                plain_text_content=message,
            )
            self._sg.send(mail)
        except Exception as exc:
            logger.error("Email send failed", extra={"error": str(exc)})
            raise NotificationError("Failed to send email") from exc
