from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from crypto_playground.core.interfaces import OrderExecutor, QuoteProvider
from crypto_playground.db.models import Execution, Order, Profile
from crypto_playground.db.session import SessionLocal
from crypto_playground.services.allocations import AllocationInput, normalize_allocations


@dataclass
class ExecutionSummary:
    execution_id: int
    status: str
    error: str | None


def execute_profile(
    profile_id: int,
    quote_provider: QuoteProvider,
    order_executor: OrderExecutor,
) -> ExecutionSummary:
    with SessionLocal() as session:
        profile = session.scalar(
            select(Profile)
            .where(Profile.id == profile_id)
            .options(
                selectinload(Profile.allocations),
                selectinload(Profile.budget),
                selectinload(Profile.schedule),
            )
        )
        if profile is None:
            raise ValueError(f"Profile {profile_id} not found")
        if not profile.enabled:
            execution = Execution(
                profile_id=profile.id,
                total_spend=0.0,
                status="skipped",
                error="profile disabled",
            )
            session.add(execution)
            session.commit()
            return ExecutionSummary(execution.id, execution.status, execution.error)

        budget = profile.budget
        if budget is None or budget.spend_amount <= 0:
            execution = Execution(
                profile_id=profile.id,
                total_spend=0.0,
                status="failed",
                error="missing or invalid budget",
            )
            session.add(execution)
            session.commit()
            return ExecutionSummary(execution.id, execution.status, execution.error)

        alloc_inputs = [
            AllocationInput(symbol=a.symbol, pct=float(a.target_pct))
            for a in (profile.allocations or [])
        ]
        allocs = normalize_allocations(alloc_inputs)
        alloc_map = {a.symbol: a.pct for a in allocs if a.symbol}
        if not alloc_map:
            execution = Execution(
                profile_id=profile.id,
                total_spend=float(budget.spend_amount),
                status="failed",
                error="no allocations",
            )
            session.add(execution)
            session.commit()
            return ExecutionSummary(execution.id, execution.status, execution.error)

        base_currency = budget.spend_currency or profile.base_currency
        total_spend = float(budget.spend_amount)
        symbols = list(alloc_map.keys())
        quotes = {q.symbol: q for q in quote_provider.get_quotes(symbols, base_currency)}

        execution = Execution(profile_id=profile.id, total_spend=total_spend, status="running")
        session.add(execution)
        session.flush()

        try:
            for symbol, pct in alloc_map.items():
                quote = quotes.get(symbol)
                if quote is None:
                    raise ValueError(f"Missing quote for {symbol}")
                notional = total_spend * (pct / 100.0)
                result = order_executor.place_market_order(symbol, notional, base_currency)
                order = Order(
                    execution_id=execution.id,
                    symbol=symbol,
                    qty=result.qty,
                    notional=result.notional,
                    price_snapshot=quote.price,
                    status=result.status,
                    exchange_order_id=result.exchange_order_id,
                )
                session.add(order)
            execution.status = "completed"
            execution.error = None
        except Exception as exc:  # noqa: BLE001
            execution.status = "failed"
            execution.error = str(exc)

        session.commit()
        return ExecutionSummary(execution.id, execution.status, execution.error)
