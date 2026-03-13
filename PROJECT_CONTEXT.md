# Crypto Playground - Project Context

## Overview
Crypto Playground is a Streamlit-based cryptocurrency Dollar Cost Averaging (DCA) tool. It features an exchange-agnostic core architecture, meaning it can interface with multiple crypto exchanges through defined adapters (currently supporting Binance).

## Architecture
The application is structured into distinct layers:
- **Core Layer (`src/crypto_playground/core`)**: Contains base interfaces that define contract requirements for exchange adapters (`QuoteProvider`, `OrderExecutor`).
- **Exchange Adapters (`src/crypto_playground/exchanges`)**: Concrete implementations of core interfaces. For example, `binance.py` implements the Binance adapter.
- **Services (`src/crypto_playground/services`)**: Business logic layer decoupled from the UI. Handles reading/writing profiles, scheduling, quote formatting, executions, and target allocations.
- **Database Layer (`src/crypto_playground/db`)**: SQLite-backed SQLAlchemy ORM models and session management.
- **UI Layer (`app.py`)**: A Streamlit application that acts as the front-end for managing profiles, previewing quotes, and triggering executions.

## Tech Stack
- **Language**: Python 3.11+
- **Frontend**: Streamlit
- **Database**: SQLite with SQLAlchemy ORM
- **Scheduling**: APScheduler (local runner)
- **Validation**: Pydantic
- **Exchanges**: python-binance (or official Binance SDK)

## Data Model (SQLAlchemy)
The database schema (`db/models.py`) consists of:
- `Profile` (`profiles` table): Configuration for a DCA strategy (exchange, base currency, enabled status).
- `Budget` (`budget` table): The spend amount and currency per profile.
- `Schedule` (`schedule` table): Frequency (daily, weekly, monthly), time of day, day of week, and timezone.
- `Allocation` (`allocations` table): Target percentage allocation for specific crypto symbols (e.g., BTC = 60%, ETH = 40%).
- `Execution` (`executions` table): Represents a single run/execution log of a profile. Tracks total spend, execution status, and errors.
- `Order` (`orders` table): Individual trades executed during an `Execution`. Contains executed quantity, notional value, price snapshots, and exchange order IDs.

## Core Workflows
1. **Profile Management**: Users configure a profile containing a budget, schedule, and symbol allocations.
2. **Quote Preview**: The system pulls live prices based on target symbols, normalizes the allocations, and computes projected order sizes.
3. **Execution**:
   - Picks a profile (manual trigger via UI or via `run_scheduler.py`).
   - Fetches prices and base currency balances.
   - Normalizes allocations and determines the notional budget per coin.
   - Submits market orders via the `OrderExecutor` implementation.
   - Logs the result to the `Execution` and `Order` tables, including partial failures.

## AI Assistant Guidelines
When assisting with this project, adhering to these rules is paramount:
1. **Maintain the Architecture**: Do not leak Streamlit `st.*` state or UI logic into the `services/` or `core/` directories.
2. **Dependency Injection**: Pass exchange implementations (`BinanceQuoteProvider`, `BinanceOrderExecutor`) to generic service functions instead of hardcoding them, to keep the system exchange-agnostic.
3. **Database Operations**: Always use the SQLAlchemy models and session dependency methods defined in `db/session.py`.
4. **Data Normalization**: Ensure that percentages are mathematically normalized before placing orders (e.g., handling cases where targets do not sum to exactly 100%).
