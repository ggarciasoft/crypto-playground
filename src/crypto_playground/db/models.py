from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Frequency(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    exchange: Mapped[str] = mapped_column(String(50), nullable=False)
    base_currency: Mapped[str] = mapped_column(String(20), default="USDT")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    budget: Mapped["Budget"] = relationship(
        back_populates="profile", uselist=False, cascade="all, delete-orphan"
    )
    schedule: Mapped["Schedule"] = relationship(
        back_populates="profile", uselist=False, cascade="all, delete-orphan"
    )
    allocations: Mapped[list["Allocation"]] = relationship(
        back_populates="profile", cascade="all, delete-orphan"
    )


class Budget(Base):
    __tablename__ = "budget"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"), unique=True)
    spend_amount: Mapped[float] = mapped_column(Float, nullable=False)
    spend_currency: Mapped[str] = mapped_column(String(20), default="USDT")

    profile: Mapped[Profile] = relationship(back_populates="budget")


class Schedule(Base):
    __tablename__ = "schedule"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"), unique=True)
    frequency: Mapped[str] = mapped_column(String(20), default=Frequency.DAILY.value)
    time_of_day: Mapped[str] = mapped_column(String(10), default="09:00")
    day_of_week: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")

    profile: Mapped[Profile] = relationship(back_populates="schedule")


class Allocation(Base):
    __tablename__ = "allocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"))
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    target_pct: Mapped[float] = mapped_column(Float, nullable=False)

    profile: Mapped[Profile] = relationship(back_populates="allocations")


class Execution(Base):
    __tablename__ = "executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id"))
    run_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    total_spend: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("executions.id"))
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    qty: Mapped[float] = mapped_column(Float, nullable=False)
    notional: Mapped[float] = mapped_column(Float, nullable=False)
    price_snapshot: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    exchange_order_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
