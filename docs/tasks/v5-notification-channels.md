# v5 — Notification Channels

**Goal:** Implement `NotificationChannelInterface` for Telegram, WhatsApp, SMS, and Email. All channels are interchangeable — the application layer only calls `send(message)`.

**Depends on:** v1 (interface)

---

## 5.1 Install Dependencies

```
python-telegram-bot==21.*
twilio==9.*
sendgrid==6.*
```

---

## 5.2 Telegram Channel

### `infrastructure/notifications/telegram_channel.py`

```python
from telegram import Bot
from domain.interfaces.notification_channel import NotificationChannelInterface

class TelegramChannel(NotificationChannelInterface):
    def __init__(self, bot_token: str, chat_id: str) -> None:
        self._bot = Bot(token=bot_token)
        self._chat_id = chat_id

    async def send(self, message: str) -> None:
        await self._bot.send_message(
            chat_id=self._chat_id,
            text=message,
            parse_mode="Markdown",
        )
```

**Config keys:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`

---

## 5.3 WhatsApp Channel (Twilio)

### `infrastructure/notifications/whatsapp_channel.py`

```python
from twilio.rest import Client
from domain.interfaces.notification_channel import NotificationChannelInterface

class WhatsappChannel(NotificationChannelInterface):
    def __init__(self, account_sid: str, auth_token: str, from_number: str, to_number: str) -> None:
        self._client = Client(account_sid, auth_token)
        self._from = f"whatsapp:{from_number}"
        self._to = f"whatsapp:{to_number}"

    async def send(self, message: str) -> None:
        self._client.messages.create(
            body=message,
            from_=self._from,
            to=self._to,
        )
```

**Config keys:** `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM`, `TWILIO_WHATSAPP_TO`

---

## 5.4 SMS Channel (Twilio)

### `infrastructure/notifications/sms_channel.py`

```python
from twilio.rest import Client
from domain.interfaces.notification_channel import NotificationChannelInterface

class SmsChannel(NotificationChannelInterface):
    def __init__(self, account_sid: str, auth_token: str, from_number: str, to_number: str) -> None:
        self._client = Client(account_sid, auth_token)
        self._from = from_number
        self._to = to_number

    async def send(self, message: str) -> None:
        self._client.messages.create(
            body=message,
            from_=self._from,
            to=self._to,
        )
```

**Config keys:** `TWILIO_SMS_FROM`, `TWILIO_SMS_TO`

---

## 5.5 Email Channel (SendGrid)

### `infrastructure/notifications/email_channel.py`

```python
import sendgrid
from sendgrid.helpers.mail import Mail
from domain.interfaces.notification_channel import NotificationChannelInterface

class EmailChannel(NotificationChannelInterface):
    def __init__(self, api_key: str, from_email: str, to_email: str) -> None:
        self._sg = sendgrid.SendGridAPIClient(api_key=api_key)
        self._from = from_email
        self._to = to_email

    async def send(self, message: str) -> None:
        mail = Mail(
            from_email=self._from,
            to_emails=self._to,
            subject="Chart-Bot Signal",
            plain_text_content=message,
        )
        self._sg.send(mail)
```

**Config keys:** `SENDGRID_API_KEY`, `EMAIL_FROM`, `EMAIL_TO`

---

## 5.6 Channel Registration Map

```python
CHANNELS: dict[str, NotificationChannelInterface] = {
    "telegram": TelegramChannel(
        bot_token=config.TELEGRAM_BOT_TOKEN,
        chat_id=config.TELEGRAM_CHAT_ID,
    ),
    "whatsapp": WhatsappChannel(
        account_sid=config.TWILIO_ACCOUNT_SID,
        auth_token=config.TWILIO_AUTH_TOKEN,
        from_number=config.TWILIO_WHATSAPP_FROM,
        to_number=config.TWILIO_WHATSAPP_TO,
    ),
    "sms": SmsChannel(
        account_sid=config.TWILIO_ACCOUNT_SID,
        auth_token=config.TWILIO_AUTH_TOKEN,
        from_number=config.TWILIO_SMS_FROM,
        to_number=config.TWILIO_SMS_TO,
    ),
    "email": EmailChannel(
        api_key=config.SENDGRID_API_KEY,
        from_email=config.EMAIL_FROM,
        to_email=config.EMAIL_TO,
    ),
}
```

---

## Acceptance Criteria

- [ ] `TelegramChannel.send()` uses Markdown parse mode.
- [ ] `WhatsappChannel` and `SmsChannel` both use the same Twilio credentials, separate numbers.
- [ ] `EmailChannel.send()` sets subject to `"Chart-Bot Signal"`.
- [ ] All `send()` methods are `async`.
- [ ] Passing an unknown channel name to `NotificationService` raises `ChannelNotFoundError`.
- [ ] Adding a new channel requires only: implement the interface + register in `CHANNELS`.
