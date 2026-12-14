"""Daily closing prices.

Primary: Yahoo Finance's public chart endpoint (unofficial, free, no key).
The provider interface makes it easy to add a second source for cross-checks.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .. import http

YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1mo&interval=1d"


@dataclass
class Quote:
    symbol: str
    close: float
    date: str
    currency: str
    source: dict


def yahoo_close(symbol: str, on_or_before: str) -> Quote:
    data = http.get_json(YAHOO.format(symbol=symbol), ttl=1800)
    result = data["chart"]["result"][0]
    meta = result["meta"]
    tz_offset = meta.get("gmtoffset", 0)
    closes = result["indicators"]["quote"][0]["close"]
    best = None
    for ts, close in zip(result.get("timestamp", []), closes):
        if close is None:
            continue
        day = dt.datetime.fromtimestamp(ts + tz_offset, dt.timezone.utc).date().isoformat()
        if day <= on_or_before:
            best = (day, close)
    if best is None:
        raise LookupError(f"No close for {symbol} on or before {on_or_before}")
    return Quote(
        symbol=symbol,
        close=float(best[1]),
        date=best[0],
        currency=meta.get("currency", "USD"),
        source={"title": f"Yahoo Finance daily close ({symbol})",
                "url": f"https://finance.yahoo.com/quote/{symbol}/history"},
    )


PROVIDERS = [yahoo_close]


def close(symbol: str, on_or_before: str) -> Quote:
    errors = []
    for provider in PROVIDERS:
        try:
            return provider(symbol, on_or_before)
        except Exception as exc:
            errors.append(f"{provider.__name__}: {exc}")
    raise LookupError("; ".join(errors))
