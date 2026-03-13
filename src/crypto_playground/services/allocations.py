from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AllocationInput:
    symbol: str
    pct: float


def normalize_allocations(items: list[AllocationInput]) -> list[AllocationInput]:
    total = sum(i.pct for i in items if i.pct > 0)
    if total <= 0:
        return []
    return [AllocationInput(i.symbol, (i.pct / total) * 100.0) for i in items if i.pct > 0]
