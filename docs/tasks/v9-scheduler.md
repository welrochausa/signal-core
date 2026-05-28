# v9 — Interval Scheduler (clock-aligned)

**Goal:** Run the analysis pipeline on a repeating wall-clock schedule (e.g. every 5 minutes at :00, :05, :10…), with per-second countdown logs while waiting.

**Depends on:** v6–v7 (`RunAnalysisUseCase`, CLI)

---

## 9.1 Module

### `application/services/scheduler_service.py`

- `VALID_INTERVALS`: `1m`, `2m`, `5m`, `10m`, `15m`, `30m`, `1h`, `4h`, `1d` (internal minutes: `1h` → 60, `4h` → 240, `1d` → 1440).
- `parse_interval(key) -> int` — raises `ValueError` on unknown key.
- `format_countdown(seconds) -> str` — e.g. `3m 59s`, `1h 0m 0s`.
- `next_fire_datetime(now, interval_minutes)` — next aligned instant **strictly after** `now`, using slots from **local midnight** every ``interval_minutes`` minutes (covers 1m … 1d uniformly).
- `seconds_until_next_fire(now=None, *, interval_minutes)` — `(next - now).total_seconds()`.
- `async def run_on_interval(execute, *, symbol, timeframe, channels, interval_key, strategy_name, sleep_fn=None)`:
  - Loop forever: compute wait → log every second → fire → `await execute(...)`.
  - On failure: log error, continue loop (do not exit).

---

## 9.2 CLI

### `app/main.py` — `schedule` command

```bash
python -m app.main schedule \
  --strategy priceAction \
  --processor mock \
  --channels telegram \
  --source mock \
  --symbol WINM26 \
  --timeframe 5m \
  --interval 5m

# Every 4 hours (local midnight-aligned)
python -m app.main schedule ... --interval 4h

# Once per calendar day at 00:00 (local)
python -m app.main schedule ... --interval 1d
```

- **Ctrl+C:** print `Scheduler stopped.` and exit cleanly (no traceback).
- Uses same `build_use_case` wiring as `run`.

---

## 9.3 Log format (examples)

```
2026-05-11 19:25:01 [INFO] scheduler — Next run in 3m 59s  (WINM26 · 5m · priceAction)
2026-05-11 19:30:00 [INFO] scheduler — Firing analysis #1  (WINM26 · 5m · priceAction)
```

---

## 9.4 Wall-clock reference

| `--interval` | Fire times (minute-of-hour) |
|---|---|
| `1m` | every minute `:00` seconds |
| `2m` | `0,2,4,...,58` |
| `5m` | `0,5,10,...,55` |
| `10m` | `0,10,20,30,40,50` |
| `15m` | `0,15,30,45` |
| `30m` | `0,30` |
| `1h` | top of each hour (`:00` every hour) |
| `4h` | `00:00`, `04:00`, `08:00`, `12:00`, `16:00`, `20:00` |
| `1d` | every calendar day at `00:00:00` (local) |

---

## Acceptance criteria

- [ ] `python -m app.main schedule --help` lists `--interval`.
- [ ] Unknown `--interval` exits with clear error before the async loop starts.
- [ ] Countdown logs once per second while waiting.
- [ ] First fire occurs at the **next** aligned boundary after start (never in the past).
- [ ] Ctrl+C stops without a traceback.
