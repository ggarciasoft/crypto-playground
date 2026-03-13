# Crypto DCA Project Plan

## Architecture
- Core layer: exchange-agnostic interfaces for `QuoteProvider`, `OrderExecutor`, `AccountInfo`.
- Exchange adapters: `binance/` first, others later.
- Services: `profile_service`, `schedule_service`, `quote_service`, `execution_service`.
- UI: Streamlit app to manage profiles, run quote preview, and trigger/manual runs.
- Scheduler: local runner (APScheduler) with per-profile schedule definitions.

## Data Model (SQLite now, DB-agnostic via ORM)
- `profiles`: name, exchange, base_currency (e.g., USDT), enabled
- `allocations`: profile_id, symbol, target_pct
- `budget`: profile_id, spend_amount, spend_currency
- `schedule`: profile_id, frequency (daily/weekly/etc), time_of_day, day_of_week, timezone
- `executions`: profile_id, run_at, total_spend, status, error
- `orders`: execution_id, symbol, qty, notional, price_snapshot, status, exchange_order_id

Rules
- Auto-normalize allocations on save.
- Quote preview uses live price snapshots and shows computed order sizes.

## Tech Stack
- Python 3.11+
- Streamlit UI
- SQLAlchemy (DB-agnostic, SQLite now)
- APScheduler for local schedules
- Pydantic for config models/validation
- Binance SDK adapter (python-binance or official)

## Execution Flow
1) Scheduler or manual trigger picks a profile.
2) Fetch balances + price quotes.
3) Normalize allocations and compute notional per coin.
4) Validate against exchange minimums/lot sizes.
5) Place market orders sequentially (or batched).
6) Persist execution + orders; store price snapshot used for quote.

## Error Handling
- Retry transient API errors with backoff.
- If one order fails: mark execution partial; continue or stop based on profile flag.
- Log and surface errors in UI; store in DB.
