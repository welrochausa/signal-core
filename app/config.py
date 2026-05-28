from pydantic import Field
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
    TELEGRAM_PERSONAL_CHAT_ID: str = ""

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

    # TradingView (optional — used only when both are non-empty before chart capture)
    TRADINGVIEW_EMAIL: str = ""
    TRADINGVIEW_PASSWORD: str = ""
    # Playwright storage state — reuse session between runs (e.g. schedule interval) without re-login
    TRADINGVIEW_STORAGE_STATE: str = "storage/tradingview_state.json"

    # Chart capture (Playwright viewport = screenshot size when full_page=False)
    CHART_VIEWPORT_WIDTH: int = Field(default=1024, ge=320, le=8192)
    CHART_VIEWPORT_HEIGHT: int = Field(default=576, ge=240, le=8192)

    # Runtime
    HEADLESS: bool = True
    DEFAULT_REPOSITORY: str = "json"
    LOG_LEVEL: str = "INFO"  # DEBUG | INFO | WARNING | ERROR | CRITICAL


config = Config()
