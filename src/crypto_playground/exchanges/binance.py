from __future__ import annotations

import os
from dataclasses import dataclass

from binance.spot import Spot

from crypto_playground.core.interfaces import OrderResult, Quote, QuoteProvider


def _build_symbol(asset: str, base_currency: str) -> str:
    return f"{asset}{base_currency}".upper()


def get_binance_credentials() -> tuple[str, str]:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    return api_key, api_secret


def get_binance_base_url() -> str | None:
    base_url = os.getenv("BINANCE_BASE_URL", "").strip()
    return base_url or None


def _client_for_quotes() -> Spot:
    base_url = get_binance_base_url()
    return Spot(base_url=base_url) if base_url else Spot()


def _client_for_trading() -> Spot:
    api_key, api_secret = get_binance_credentials()
    if not api_key or not api_secret:
        raise RuntimeError("Missing BINANCE_API_KEY or BINANCE_API_SECRET")
    base_url = get_binance_base_url()
    return Spot(api_key=api_key, api_secret=api_secret, base_url=base_url) if base_url else Spot(
        api_key=api_key, api_secret=api_secret
    )


@dataclass
class BinanceQuoteProvider(QuoteProvider):
    def get_quotes(self, symbols: list[str], base_currency: str) -> list[Quote]:
        client = _client_for_quotes()
        results: list[Quote] = []
        for symbol in symbols:
            pair = _build_symbol(symbol, base_currency)
            data = client.ticker_price(symbol=pair)
            price = float(data["price"])
            results.append(Quote(symbol=symbol, price=price))
        return results


@dataclass
class BinanceOrderExecutor:
    def place_market_order(self, symbol: str, notional: float, base_currency: str) -> OrderResult:
        client = _client_for_trading()
        pair = _build_symbol(symbol, base_currency)
        data = client.new_order(
            symbol=pair,
            side="BUY",
            type="MARKET",
            quoteOrderQty=notional,
        )
        executed_qty = float(data.get("executedQty", 0) or 0)
        cum_quote_qty = float(data.get("cummulativeQuoteQty", 0) or 0)
        price = (cum_quote_qty / executed_qty) if executed_qty else 0.0
        return OrderResult(
            symbol=symbol,
            notional=cum_quote_qty or notional,
            qty=executed_qty,
            price=price,
            status=str(data.get("status", "unknown")).lower(),
            exchange_order_id=str(data.get("orderId", "")) or None,
        )
