# v10 — Professional Colored Logging

**Goal:** Replace plain `logging.basicConfig` with colorized, readable terminal output using Rich’s `RichHandler`, without changing existing `logger.info` / `logger.error` call sites.

**Depends on:** v7 (CLI entry)

---

## 10.1 Module

### `app/logging.py`

- `setup_logging(level: str = "INFO")` — configures the **root** logger with:
  - `RichHandler` writing to **stderr** (`Console(stderr=True)`).
  - `rich_tracebacks=True`, `tracebacks_show_locals=False`, `show_path=False`, `markup=True`.
  - `force=True` so re-configuration replaces any prior handlers.
- `level` is resolved with `getattr(logging, level.upper(), logging.INFO)` (invalid strings fall back to `INFO`).

---

## 10.2 Config

### `app/config.py`

- `LOG_LEVEL: str = "INFO"` — overridable via `.env` (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`).

### `.env.example`

```dotenv
LOG_LEVEL=INFO
```

---

## 10.3 CLI wiring

### `app/main.py`

- Remove inline `logging.basicConfig(...)`.
- After Typer import: `from app.config import config` and `from app.logging import setup_logging`, then `setup_logging(level=config.LOG_LEVEL)` at import time so all commands share the same handler.

---

## 10.4 Dependency

### `requirements.txt`

- Explicit `rich>=13.7` (Typer often pulls Rich transitively; pin for reproducibility).

---

## Acceptance criteria

- [ ] Running `python -m app.main run --help` shows no duplicate log format; errors show Rich tracebacks when exceptions propagate to logging.
- [ ] `LOG_LEVEL=DEBUG` in `.env` increases verbosity without code changes.
- [ ] No edits required in `application/`, `domain/`, or `infrastructure/` log call sites.
