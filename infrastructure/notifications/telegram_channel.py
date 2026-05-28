from __future__ import annotations

import logging
from io import BytesIO
from pathlib import Path

from telegram import Bot, InputFile
from telegram.error import BadRequest, TelegramError

from domain.interfaces.notification_channel import NotificationChannelInterface
from domain.exceptions import NotificationError

logger = logging.getLogger(__name__)

# Telegram photo limits (approx.); oversize images often trigger Image_process_failed.
_MAX_SIDE = 4096
_JPEG_QUALITY = 88


def _chart_as_telegram_jpeg(image_path: Path) -> tuple[BytesIO, str]:
    """Flatten to RGB JPEG — Telegram often rejects raw Playwright PNG (RGBA / Image_process_failed)."""
    from PIL import Image

    with Image.open(image_path) as src:
        rgba = src.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[3])
        im = background

        w, h = im.size
        if w > _MAX_SIDE or h > _MAX_SIDE:
            im.thumbnail((_MAX_SIDE, _MAX_SIDE), Image.Resampling.LANCZOS)

        buf = BytesIO()
        im.save(buf, format="JPEG", quality=_JPEG_QUALITY, optimize=True)
        buf.seek(0)
        return buf, "chart.jpg"


class TelegramChannel(NotificationChannelInterface):
    def __init__(self, bot_token: str, chat_id: str) -> None:
        self._bot = Bot(token=bot_token)
        self._chat_id = chat_id

    async def send(self, message: str, *, image_path: str | None = None) -> None:
        try:
            await self._bot.send_message(
                chat_id=self._chat_id,
                text=message,
                parse_mode="Markdown",
            )
        except Exception as exc:
            logger.error("Telegram send failed", extra={"error": str(exc)})
            raise NotificationError("Failed to send Telegram message") from exc

        if not image_path:
            return

        p = Path(image_path)
        if not p.is_file():
            logger.warning(
                "Telegram: image_path set but file missing; skipping photo",
                extra={"path": str(p)},
            )
            return

        try:
            jpeg_buf, filename = _chart_as_telegram_jpeg(p)
        except Exception as exc:
            logger.warning(
                "Telegram: could not re-encode chart for photo (%s); trying raw file as document",
                exc,
                extra={"path": str(p)},
            )
            await self._send_chart_fallback_files(p)
            return

        try:
            await self._bot.send_photo(
                chat_id=self._chat_id,
                photo=InputFile(jpeg_buf, filename=filename),
            )
            logger.info("Telegram chart photo sent", extra={"path": str(p)})
        except BadRequest as exc:
            logger.warning(
                "Telegram send_photo rejected (%s); sending as document",
                exc,
                extra={"path": str(p)},
            )
            try:
                doc_buf, doc_name = _chart_as_telegram_jpeg(p)
                await self._bot.send_document(
                    chat_id=self._chat_id,
                    document=InputFile(doc_buf, filename=doc_name),
                )
                logger.info("Telegram chart sent as document", extra={"path": str(p)})
            except TelegramError as doc_exc:
                logger.error(
                    "Telegram chart upload failed after photo retry: %s",
                    doc_exc,
                    extra={"path": str(p)},
                )
        except TelegramError as exc:
            logger.error("Telegram chart photo failed: %s", exc, extra={"path": str(p)})

    async def _send_chart_fallback_files(self, p: Path) -> None:
        """If Pillow cannot read the PNG, try original bytes as document then raw photo."""
        try:
            data = p.read_bytes()
            await self._bot.send_document(
                chat_id=self._chat_id,
                document=InputFile(BytesIO(data), filename=p.name),
            )
            logger.info("Telegram chart sent as document (raw)", extra={"path": str(p)})
        except TelegramError as exc:
            logger.error("Telegram document fallback failed: %s", exc, extra={"path": str(p)})
