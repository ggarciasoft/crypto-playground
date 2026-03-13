from __future__ import annotations

from dataclasses import dataclass
from datetime import time

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from crypto_playground.exchanges.binance import BinanceOrderExecutor, BinanceQuoteProvider
from crypto_playground.services.executor import execute_profile
from crypto_playground.services.profiles import list_active_profiles


@dataclass
class ScheduleSpec:
    frequency: str
    time_of_day: str
    day_of_week: str | None
    timezone: str = "UTC"


def _parse_time_of_day(value: str) -> time:
    parts = (value or "09:00").split(":")
    hour = int(parts[0]) if parts[0].isdigit() else 9
    minute = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    return time(hour=hour, minute=minute)


def _build_trigger(spec: ScheduleSpec) -> CronTrigger:
    run_time = _parse_time_of_day(spec.time_of_day)
    if spec.frequency == "weekly":
        return CronTrigger(
            day_of_week=(spec.day_of_week or "mon"),
            hour=run_time.hour,
            minute=run_time.minute,
            timezone=spec.timezone,
        )
    if spec.frequency == "monthly":
        day = spec.day_of_week or "1"
        return CronTrigger(
            day=day,
            hour=run_time.hour,
            minute=run_time.minute,
            timezone=spec.timezone,
        )
    return CronTrigger(
        hour=run_time.hour,
        minute=run_time.minute,
        timezone=spec.timezone,
    )


def _run_profile(profile_id: int):
    quote_provider = BinanceQuoteProvider()
    order_executor = BinanceOrderExecutor()
    execute_profile(profile_id, quote_provider, order_executor)


def build_scheduler() -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone="UTC")
    for profile in list_active_profiles():
        if profile.schedule is None:
            continue
        spec = ScheduleSpec(
            frequency=profile.schedule.frequency,
            time_of_day=profile.schedule.time_of_day,
            day_of_week=profile.schedule.day_of_week,
            timezone=profile.schedule.timezone or "UTC",
        )
        trigger = _build_trigger(spec)
        scheduler.add_job(
            _run_profile,
            trigger=trigger,
            id=f"profile:{profile.id}",
            replace_existing=True,
            args=[profile.id],
        )
    return scheduler
