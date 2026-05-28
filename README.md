# chart-bot

AI-powered trading signal generator. Captures chart screenshots, analyzes them with OpenAI or Claude, and sends alerts via Telegram, WhatsApp, SMS, or Email.

## Quick Start

```bash
cp .env.example .env
# fill in your API keys

pip install -r requirements.txt
playwright install chromium

python -m app.main run \
  --strategy priceAction \
  --processor mock \
  --channels telegram \
  --source mock \
  --symbol WINM26 \
  --timeframe 5m

# For --source tradingView, set TRADINGVIEW_EMAIL and TRADINGVIEW_PASSWORD in .env first.

# Same pipeline on a wall-clock schedule (e.g. every 5m at :00, :05, …); Ctrl+C to stop
python -m app.main schedule \
  --strategy priceAction \
  --processor mock \
  --channels telegram \
  --source mock \
  --symbol WINM26 \
  --timeframe 5m \
  --interval 5m
```

## CLI Options

| Option | Values | Default |
|--------|--------|---------|
| `--strategy` | `priceAction`, `ema`, `scalping` | required |
| `--processor` | `openAi`, `claude`, `mock` | required |
| `--channels` | `telegram,whatsapp,sms,email` (comma-separated) | required |
| `--source` | `tradingView`, `investing`, `mock` | `tradingView` |
| `--symbol` | any ticker, e.g. `WINM26` | required |
| `--timeframe` | `1m`, `5m`, `15m`, `1h`, `4h`, `1d` | `5m` |
| `--repository` | `mongodb`, `json` | from `.env` |

Use `python -m app.main schedule …` with `--interval` (`1m`, `2m`, `5m`, `10m`, `15m`, `30m`, `1h`, `4h`, `1d`) for clock-aligned repeats from local midnight; logs countdown every second until each run.

### TradingView account (optional)

To capture charts while logged into your TradingView account, set in `.env`:

- `TRADINGVIEW_EMAIL` — account email
- `TRADINGVIEW_PASSWORD` — account password  
- `HEADLESS=false` — recommended for first runs so you can solve captcha or 2FA in the visible browser. With the window open, the login flow **pauses twice** and prints instructions on stderr: press **Enter** in the terminal after solving any captcha (before submit, and again after submit when the session is ready).

For `--source tradingView`, **both** `TRADINGVIEW_EMAIL` and `TRADINGVIEW_PASSWORD` must be set in `.env`; otherwise `run` and `schedule` exit immediately with an error (no capture attempt). With `HEADLESS=true`, there is no terminal pause for captcha (automated login may time out).

Chart navigation waits for `domcontentloaded` (not `networkidle`), because TradingView keeps long-lived connections. Symbols containing `:` are URL-encoded in the chart link; the PNG filename uses a filesystem-safe stem, while the analysis still uses your `--symbol` string.

After the **first successful** capture with email/password set, cookies are written to `TRADINGVIEW_STORAGE_STATE` (default `storage/tradingview_state.json`). Later `run` ticks load that file in a **new** browser. With **`schedule --source tradingView`**, the **same Chromium tab stays open** between interval ticks: each tick only reloads the chart, screenshots, then runs the AI pipeline; the browser closes when you stop the scheduler (Ctrl+C) or on error.

Delete that file if you need to log in again or the session expired.

## Architecture

```
App → Application → Domain ← Infrastructure
```

| Layer | Path | Responsibility |
|-------|------|----------------|
| Domain | `domain/` | Pure business rules. No I/O. |
| Application | `application/` | Use cases. Depends on domain interfaces only. |
| Infrastructure | `infrastructure/` | OpenAI, Claude, MongoDB, Telegram, etc. |
| App | `app/` | CLI, DI container, config. |

## Docker

```bash
docker compose up
```

## Tests

```bash
pytest tests/unit          # no external services needed
pytest tests/feature       # requires Docker services
```
