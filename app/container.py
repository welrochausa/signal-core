from __future__ import annotations

from app.config import config
from domain.strategies.price_action_strategy import PriceActionStrategy
from domain.strategies.ema_strategy import EmaStrategy
from domain.strategies.scalping_strategy import ScalpingStrategy
from domain.exceptions import (
    ProcessorNotFoundError,
    RepositoryNotFoundError,
    SourceNotFoundError,
    StrategyNotFoundError,
)

from infrastructure.chart_capture.trading_view_capture import TradingViewCapture
from infrastructure.chart_capture.investing_capture import InvestingCapture
from infrastructure.chart_capture.mock_capture import MockCapture
from infrastructure.ai_processors.openai_processor import OpenAiProcessor
from infrastructure.ai_processors.claude_processor import ClaudeProcessor
from infrastructure.ai_processors.mock_processor import MockProcessor
from infrastructure.repositories.json_file_repository import JsonFileRepository
from infrastructure.notifications.telegram_channel import TelegramChannel
from infrastructure.notifications.whatsapp_channel import WhatsappChannel
from infrastructure.notifications.sms_channel import SmsChannel
from infrastructure.notifications.email_channel import EmailChannel

from application.services.notification_service import NotificationService
from application.services.analysis_service import AnalysisService
from application.use_cases.run_analysis import RunAnalysisUseCase

# MongoDB is optional — only initialised when credentials are present
_mongo_repository = None
if config.MONGODB_URI:
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        from infrastructure.repositories.mongodb_analysis_repository import MongodbAnalysisRepository

        _mongo_client = AsyncIOMotorClient(config.MONGODB_URI)
        _mongo_db = _mongo_client[config.MONGODB_DB]
        _mongo_repository = MongodbAnalysisRepository(_mongo_db["chart_analyses"])
    except ImportError:
        pass

# ── Repositories ─────────────────────────────────────────────────────────────
REPOSITORIES = {"json": JsonFileRepository()}
if _mongo_repository:
    REPOSITORIES["mongodb"] = _mongo_repository

# ── Chart sources ─────────────────────────────────────────────────────────────
CHART_CAPTURES = {
    "tradingView": TradingViewCapture(
        headless=config.HEADLESS,
        tradingview_email=config.TRADINGVIEW_EMAIL,
        tradingview_password=config.TRADINGVIEW_PASSWORD,
        storage_state_path=config.TRADINGVIEW_STORAGE_STATE,
        viewport_width=config.CHART_VIEWPORT_WIDTH,
        viewport_height=config.CHART_VIEWPORT_HEIGHT,
    ),
    "investing": InvestingCapture(
        headless=config.HEADLESS,
        viewport_width=config.CHART_VIEWPORT_WIDTH,
        viewport_height=config.CHART_VIEWPORT_HEIGHT,
    ),
    "mock": MockCapture(),
}

# ── AI processors ─────────────────────────────────────────────────────────────
AI_PROCESSORS = {
    "mock": MockProcessor(),
}
_valid_key = lambda k: bool(k) and not k.startswith("sk-...")  # noqa: E731

if _valid_key(config.OPENAI_API_KEY):
    AI_PROCESSORS["openAi"] = OpenAiProcessor(api_key=config.OPENAI_API_KEY)
if _valid_key(config.ANTHROPIC_API_KEY):
    AI_PROCESSORS["claude"] = ClaudeProcessor(api_key=config.ANTHROPIC_API_KEY)

# ── Notification channels ─────────────────────────────────────────────────────
CHANNELS = {}
if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
    CHANNELS["telegram"] = TelegramChannel(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
if config.TWILIO_ACCOUNT_SID and config.TWILIO_WHATSAPP_FROM:
    CHANNELS["whatsapp"] = WhatsappChannel(
        config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN,
        config.TWILIO_WHATSAPP_FROM, config.TWILIO_WHATSAPP_TO,
    )
if config.TWILIO_ACCOUNT_SID and config.TWILIO_SMS_FROM:
    CHANNELS["sms"] = SmsChannel(
        config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN,
        config.TWILIO_SMS_FROM, config.TWILIO_SMS_TO,
    )
if config.SENDGRID_API_KEY and config.EMAIL_FROM:
    CHANNELS["email"] = EmailChannel(
        config.SENDGRID_API_KEY, config.EMAIL_FROM, config.EMAIL_TO,
    )

# ── Strategies ────────────────────────────────────────────────────────────────
STRATEGIES = {
    "priceAction": PriceActionStrategy(),
    "ema": EmaStrategy(),
    "scalping": ScalpingStrategy(),
}

# ── Shared services ───────────────────────────────────────────────────────────
notification_service = NotificationService(CHANNELS)


def _get_default_repository():
    try:
        return REPOSITORIES[config.DEFAULT_REPOSITORY]
    except KeyError as exc:
        raise RepositoryNotFoundError(
            f"Default repository '{config.DEFAULT_REPOSITORY}' not available. "
            f"Available: {', '.join(sorted(REPOSITORIES.keys()))}"
        ) from exc


analysis_service = AnalysisService(_get_default_repository())


def build_use_case(
    strategy: str,
    processor: str,
    source: str,
    repository: str = config.DEFAULT_REPOSITORY,
) -> RunAnalysisUseCase:
    if strategy not in STRATEGIES:
        raise StrategyNotFoundError(f"Unknown strategy '{strategy}'. Available: {list(STRATEGIES)}")
    if processor not in AI_PROCESSORS:
        raise ProcessorNotFoundError(f"Unknown processor '{processor}'. Available: {list(AI_PROCESSORS)}")
    if source not in CHART_CAPTURES:
        raise SourceNotFoundError(f"Unknown source '{source}'. Available: {list(CHART_CAPTURES)}")
    if repository not in REPOSITORIES:
        raise RepositoryNotFoundError(
            f"Unknown repository '{repository}'. Available: {list(REPOSITORIES)}"
        )

    return RunAnalysisUseCase(
        chart_capture=CHART_CAPTURES[source],
        ai_processor=AI_PROCESSORS[processor],
        repository=REPOSITORIES[repository],
        notification_service=notification_service,
        strategy=STRATEGIES[strategy],
    )
