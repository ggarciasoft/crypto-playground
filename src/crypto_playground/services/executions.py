from __future__ import annotations

from datetime import datetime

from sqlalchemy import select

from crypto_playground.db.models import Execution, Order
from crypto_playground.db.session import SessionLocal


def record_execution(profile_id: int, total_spend: float, status: str, error: str | None = None) -> Execution:
    with SessionLocal() as session:
        execution = Execution(
            profile_id=profile_id,
            run_at=datetime.utcnow(),
            total_spend=total_spend,
            status=status,
            error=error,
        )
        session.add(execution)
        session.commit()
        session.refresh(execution)
        return execution


def get_last_execution(profile_id: int) -> Execution | None:
    with SessionLocal() as session:
        return session.scalar(
            select(Execution)
            .where(Execution.profile_id == profile_id)
            .order_by(Execution.run_at.desc())
        )


def list_orders_for_execution(execution_id: int) -> list[Order]:
    with SessionLocal() as session:
        rows = session.execute(
            select(Order).where(Order.execution_id == execution_id).order_by(Order.id)
        ).scalars()
        return list(rows)


def list_executions(
    profile_id: int,
    *,
    limit: int = 20,
    status: str | None = None,
) -> list[Execution]:
    with SessionLocal() as session:
        stmt = select(Execution).where(Execution.profile_id == profile_id)
        if status:
            stmt = stmt.where(Execution.status == status)
        rows = session.execute(stmt.order_by(Execution.run_at.desc()).limit(limit)).scalars()
        return list(rows)
