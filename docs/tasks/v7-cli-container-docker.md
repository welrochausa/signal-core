# v7 — CLI, DI Container, Config & Docker

**Goal:** Wire everything together. The CLI is the single entry point. The DI container builds the object graph. Config loads from environment variables. Docker containerises the bot.

**Depends on:** v1–v6

---

## 7.1 Install Dependencies

```
typer==0.12.*
python-dotenv==1.*
pydantic-settings==2.*
```

---

## 7.2 Config

### `app/config.py`

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # AI
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # MongoDB
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "chartbot"

    # PostgreSQL (optional)
    POSTGRES_DSN: str = ""

    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    # Twilio
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = ""
    TWILIO_WHATSAPP_TO: str = ""
    TWILIO_SMS_FROM: str = ""
    TWILIO_SMS_TO: str = ""

    # SendGrid
    SENDGRID_API_KEY: str = ""
    EMAIL_FROM: str = ""
    EMAIL_TO: str = ""

    # Runtime
    HEADLESS: bool = True
    DEFAULT_REPOSITORY: str = "mongodb"   # "mongodb" | "sql" | "json"

config = Config()
```

---

## 7.3 DI Container

### `app/container.py`

```python
from app.config import config
from domain.strategies.price_action_strategy import PriceActionStrategy
from domain.strategies.ema_strategy import EmaStrategy
from domain.strategies.scalping_strategy import ScalpingStrategy
from domain.exceptions import StrategyNotFoundError

from infrastructure.chart_capture.trading_view_capture import TradingViewCapture
from infrastructure.chart_capture.investing_capture import InvestingCapture
from infrastructure.ai_processors.openai_processor import OpenAiProcessor
from infrastructure.ai_processors.claude_processor import ClaudeProcessor
from infrastructure.ai_processors.mock_processor import MockProcessor
from infrastructure.repositories.mongodb_analysis_repository import MongodbAnalysisRepository
from infrastructure.repositories.json_file_repository import JsonFileRepository
from infrastructure.notifications.telegram_channel import TelegramChannel
from infrastructure.notifications.whatsapp_channel import WhatsappChannel
from infrastructure.notifications.sms_channel import SmsChannel
from infrastructure.notifications.email_channel import EmailChannel

from application.services.notification_service import NotificationService
from application.services.analysis_service import AnalysisService
from application.use_cases.run_analysis import RunAnalysisUseCase

from motor.motor_asyncio import AsyncIOMotorClient

# ── Storage ─────────────────────────────────────────────────────────────────
_mongo_client = AsyncIOMotorClient(config.MONGODB_URI)
_mongo_db = _mongo_client[config.MONGODB_DB]

REPOSITORIES = {
    "mongodb": MongodbAnalysisRepository(_mongo_db["chart_analyses"]),
    "json": JsonFileRepository(),
}

# ── Chart sources ────────────────────────────────────────────────────────────
CHART_CAPTURES = {
    "tradingView": TradingViewCapture(headless=config.HEADLESS),
    "investing": InvestingCapture(headless=config.HEADLESS),
}

# ── AI processors ────────────────────────────────────────────────────────────
AI_PROCESSORS = {
    "openAi": OpenAiProcessor(api_key=config.OPENAI_API_KEY),
    "claude": ClaudeProcessor(api_key=config.ANTHROPIC_API_KEY),
    "mock": MockProcessor(),
}

# ── Notification channels ────────────────────────────────────────────────────
CHANNELS = {
    "telegram": TelegramChannel(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID),
    "whatsapp": WhatsappChannel(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN,
                                config.TWILIO_WHATSAPP_FROM, config.TWILIO_WHATSAPP_TO),
    "sms": SmsChannel(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN,
                      config.TWILIO_SMS_FROM, config.TWILIO_SMS_TO),
    "email": EmailChannel(config.SENDGRID_API_KEY, config.EMAIL_FROM, config.EMAIL_TO),
}

# ── Strategies ───────────────────────────────────────────────────────────────
STRATEGIES = {
    "priceAction": PriceActionStrategy(),
    "ema": EmaStrategy(),
    "scalping": ScalpingStrategy(),
}

# ── Services ─────────────────────────────────────────────────────────────────
notification_service = NotificationService(CHANNELS)
analysis_service = AnalysisService(REPOSITORIES[config.DEFAULT_REPOSITORY])


def build_use_case(
    strategy: str,
    processor: str,
    source: str,
    repository: str = config.DEFAULT_REPOSITORY,
) -> RunAnalysisUseCase:
    if strategy not in STRATEGIES:
        raise StrategyNotFoundError(f"Unknown strategy: {strategy}")
    return RunAnalysisUseCase(
        chart_capture=CHART_CAPTURES[source],
        ai_processor=AI_PROCESSORS[processor],
        repository=REPOSITORIES[repository],
        notification_service=notification_service,
        strategy=STRATEGIES[strategy],
    )
```

---

## 7.4 CLI Entry Point

### `app/main.py`

```python
import asyncio
import typer
from app.container import build_use_case

app = typer.Typer(help="chart-bot — AI-powered trading signal generator")

@app.command()
def run(
    strategy: str  = typer.Option(..., help="priceAction | ema | scalping"),
    processor: str = typer.Option(..., help="openAi | claude | mock"),
    channels: str  = typer.Option(..., help="Comma-separated: telegram,whatsapp,sms,email"),
    source: str    = typer.Option("tradingView", help="tradingView | investing"),
    symbol: str    = typer.Option(..., help="Ticker symbol e.g. WINM26"),
    timeframe: str = typer.Option("5m", help="1m | 5m | 15m | 1h | 4h | 1d"),
) -> None:
    channel_list = [c.strip() for c in channels.split(",")]
    use_case = build_use_case(strategy=strategy, processor=processor, source=source)
    result = asyncio.run(use_case.execute(symbol=symbol, timeframe=timeframe, channels=channel_list))
    typer.echo(f"✅  Decision: {result.get('decision')}  |  Confidence: {result.get('confidence')}%")

if __name__ == "__main__":
    app()
```

**Example run:**
```bash
python -m app.main run \
  --strategy priceAction \
  --processor openAi \
  --channels "whatsapp,telegram" \
  --source tradingView \
  --symbol WINM26 \
  --timeframe 5m
```

---

## 7.5 `.env.example`

```dotenv
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=chartbot
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_WHATSAPP_FROM=+14155238886
TWILIO_WHATSAPP_TO=+55119...
TWILIO_SMS_FROM=
TWILIO_SMS_TO=
SENDGRID_API_KEY=
EMAIL_FROM=bot@example.com
EMAIL_TO=trader@example.com
HEADLESS=true
DEFAULT_REPOSITORY=mongodb
```

---

## 7.6 Docker

### `Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libnss3 libxss1 libasound2 libatk-bridge2.0-0 libgtk-3-0 \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium --with-deps

COPY . .

ENTRYPOINT ["python", "-m", "app.main", "run"]
```

### `docker-compose.yml`

```yaml
services:
  bot:
    build: .
    env_file: .env
    volumes:
      - ./storage:/app/storage
    depends_on:
      - mongo

  mongo:
    image: mongo:7
    ports:
      - "27017:27017"
    volumes:
      - mongo_data:/data/db

volumes:
  mongo_data:
```

---

## Acceptance Criteria

- [ ] `python -m app.main run --help` shows all options with descriptions.
- [ ] Unknown `--strategy` value prints a clear error and exits with code 1.
- [ ] All secrets loaded from `.env` — no hard-coded values in `container.py`.
- [ ] `docker compose up bot` runs the full pipeline end-to-end.
- [ ] Adding a new processor, source, or channel requires only: implement interface + one line in `container.py`.
