from dataclasses import dataclass


@dataclass
class Quote:
    symbol: str
    price: float


@dataclass
class OrderResult:
    symbol: str
    notional: float
    qty: float
    price: float
    status: str
    exchange_order_id: str | None = None


class QuoteProvider:
    def get_quotes(self, symbols: list[str], base_currency: str) -> list[Quote]:
        raise NotImplementedError


class OrderExecutor:
    def place_market_order(self, symbol: str, notional: float, base_currency: str) -> OrderResult:
        raise NotImplementedError
