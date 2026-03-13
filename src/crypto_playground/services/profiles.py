from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from crypto_playground.db.models import Allocation, Budget, Profile, Schedule
from crypto_playground.db.session import SessionLocal


@dataclass
class ProfileData:
    name: str
    exchange: str
    base_currency: str
    enabled: bool
    spend_amount: float
    spend_currency: str
    frequency: str
    time_of_day: str
    day_of_week: str | None
    allocations: list[dict[str, float]]


def list_profile_names() -> list[str]:
    with SessionLocal() as session:
        rows = session.execute(select(Profile.name).order_by(Profile.name)).all()
    return [r[0] for r in rows]


def list_active_profiles() -> list[Profile]:
    with SessionLocal() as session:
        rows = session.execute(
            select(Profile)
            .where(Profile.enabled.is_(True))
            .options(selectinload(Profile.schedule), selectinload(Profile.budget))
            .order_by(Profile.name)
        ).scalars()
        return list(rows)


def load_profile_data(name: str) -> ProfileData | None:
    with SessionLocal() as session:
        profile = session.scalar(select(Profile).where(Profile.name == name))
        if not profile:
            return None
        budget = profile.budget
        schedule = profile.schedule
        allocations = [
            {"symbol": a.symbol, "pct": float(a.target_pct)} for a in (profile.allocations or [])
        ]
        return ProfileData(
            name=profile.name,
            exchange=profile.exchange,
            base_currency=profile.base_currency,
            enabled=profile.enabled,
            spend_amount=float(budget.spend_amount) if budget else 0.0,
            spend_currency=budget.spend_currency if budget else profile.base_currency,
            frequency=schedule.frequency if schedule else "daily",
            time_of_day=schedule.time_of_day if schedule else "09:00",
            day_of_week=schedule.day_of_week if schedule else "",
            allocations=allocations,
        )


def save_profile_data(
    *,
    name: str,
    exchange: str,
    base_currency: str,
    enabled: bool,
    spend_amount: float,
    spend_currency: str,
    frequency: str,
    time_of_day: str,
    day_of_week: str | None,
    allocations: Iterable[dict[str, float]],
) -> Profile:
    with SessionLocal() as session:
        profile = session.scalar(select(Profile).where(Profile.name == name))
        if profile is None:
            profile = Profile(
                name=name,
                exchange=exchange,
                base_currency=base_currency,
                enabled=enabled,
            )
            session.add(profile)
            session.flush()
        else:
            profile.exchange = exchange
            profile.base_currency = base_currency
            profile.enabled = enabled

        if profile.budget is None:
            profile.budget = Budget(
                profile_id=profile.id, spend_amount=spend_amount, spend_currency=spend_currency
            )
        else:
            profile.budget.spend_amount = spend_amount
            profile.budget.spend_currency = spend_currency

        if profile.schedule is None:
            profile.schedule = Schedule(
                profile_id=profile.id,
                frequency=frequency,
                time_of_day=time_of_day,
                day_of_week=day_of_week or None,
                timezone="UTC",
            )
        else:
            profile.schedule.frequency = frequency
            profile.schedule.time_of_day = time_of_day
            profile.schedule.day_of_week = day_of_week or None

        profile.allocations.clear()
        for item in allocations:
            symbol = (item.get("symbol") or "").strip().upper()
            pct = float(item.get("pct") or 0)
            if not symbol or pct <= 0:
                continue
            profile.allocations.append(Allocation(symbol=symbol, target_pct=pct))

        session.commit()
        session.refresh(profile)
        return profile


def delete_profile(name: str) -> bool:
    with SessionLocal() as session:
        profile = session.scalar(select(Profile).where(Profile.name == name))
        if profile is None:
            return False
        session.delete(profile)
        session.commit()
        return True


def get_profile_id(name: str) -> int | None:
    with SessionLocal() as session:
        return session.scalar(select(Profile.id).where(Profile.name == name))
