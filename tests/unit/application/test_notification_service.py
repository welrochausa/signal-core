import pytest
from unittest.mock import AsyncMock

from application.services.notification_service import NotificationService
from domain.exceptions import ChannelNotFoundError, NotificationError


@pytest.mark.asyncio
async def test_send_calls_correct_channel():
    telegram = AsyncMock()
    service = NotificationService({"telegram": telegram})

    await service.send(["telegram"], "hello")

    telegram.send.assert_awaited_once_with("hello", image_path=None)


@pytest.mark.asyncio
async def test_send_multiple_channels():
    telegram = AsyncMock()
    whatsapp = AsyncMock()
    service = NotificationService({"telegram": telegram, "whatsapp": whatsapp})

    await service.send(["telegram", "whatsapp"], "signal")

    telegram.send.assert_awaited_once_with("signal", image_path=None)
    whatsapp.send.assert_awaited_once_with("signal", image_path=None)


@pytest.mark.asyncio
async def test_send_forwards_image_path_to_channel():
    telegram = AsyncMock()
    service = NotificationService({"telegram": telegram})

    await service.send(["telegram"], "signal", image_path="/tmp/chart.png")

    telegram.send.assert_awaited_once_with("signal", image_path="/tmp/chart.png")


@pytest.mark.asyncio
async def test_raises_channel_not_found_for_unknown():
    service = NotificationService({})

    with pytest.raises(ChannelNotFoundError, match="unknown"):
        await service.send(["unknown"], "hello")


@pytest.mark.asyncio
async def test_raises_channel_not_found_with_channel_name():
    service = NotificationService({"telegram": AsyncMock()})

    with pytest.raises(ChannelNotFoundError):
        await service.send(["telegram", "sms"], "test")


@pytest.mark.asyncio
async def test_notification_error_from_channel_is_not_wrapped():
    """Channels that already raise NotificationError must not get a nested wrapper."""
    telegram = AsyncMock()
    original = NotificationError("Telegram API rejected message")
    telegram.send = AsyncMock(side_effect=original)
    service = NotificationService({"telegram": telegram})

    with pytest.raises(NotificationError) as info:
        await service.send(["telegram"], "hello")

    assert info.value is original
