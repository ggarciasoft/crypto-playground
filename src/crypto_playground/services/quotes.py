from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from crypto_playground.core.interfaces import Quote, QuoteProvider


@dataclass
class QuoteLine:
    symbol: str
    price: float
    notional: float
    qty: float


def build_quote_preview(
    quote_provider: QuoteProvider,
    symbols: Iterable[str],
    total_spend: float,
    allocations: dict[str, float],
    base_currency: str,
) -> list[QuoteLine]:
    quotes = {q.symbol: q for q in quote_provider.get_quotes(list(symbols), base_currency)}
    lines: list[QuoteLine] = []
    for symbol, pct in allocations.items():
        quote = quotes.get(symbol)
        if quote is None:
            continue
        notional = total_spend * (pct / 100.0)
        qty = notional / quote.price if quote.price else 0
        lines.append(QuoteLine(symbol=symbol, price=quote.price, notional=notional, qty=qty))
    return lines
