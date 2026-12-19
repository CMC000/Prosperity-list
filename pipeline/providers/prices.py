"""Daily closing prices.

Yahoo Finance's public chart endpoint (unofficial, free, no key), tried on both of its hosts.
The provider list makes it easy to add an independent second source.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .. import http

YAHOO = "https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}?range=1mo&interval=1d"


@dataclass
class Quote:
    symbol: str
    close: float
    date: str
    currency: str
    source: dict


def _yahoo(host: str, symbol: str, on_or_before: str) -> Quote:
    url = YAHOO.format(host=host, symbol=symbol)
    try:
        data = http.get_json(url, ttl=1800)
    except ValueError as exc:   # 200 OK but not JSON, e.g. a block or consent page
        http.forget(url)
        raise LookupError(f"Yahoo returned a non-JSON response for {symbol}; "
                          "the request may have been rate-limited or blocked") from exc
    try:
        result = data["chart"]["result"][0]
        meta = result["meta"]
        closes = result["indicators"]["quote"][0]["close"]
        if not result.get("timestamp") or not closes:
            raise ValueError("empty series")
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        # Don't leave a bad body in the cache: the next attempt should refetch.
        http.forget(url)
        detail = ""
        if isinstance(data, dict) and (data.get("chart") or {}).get("error"):
            detail = f": {data['chart']['error']}"
        raise LookupError(
            f"Yahoo returned no usable chart data for {symbol} ({type(exc).__name__}){detail}; "
            "the request may have been rate-limited or blocked") from exc
    tz_offset = meta.get("gmtoffset", 0)
    timestamps = result.get("timestamp", [])
    best = None
    for ts, close in zip(timestamps, closes):
        if close is None:
            continue
        day = dt.datetime.fromtimestamp(ts + tz_offset, dt.timezone.utc).date().isoformat()
        if day <= on_or_before:
            best = (day, close)
    # Right after the bell Yahoo leaves the finished session's bar without a close for hours, while
    # meta.regularMarketPrice already is the official close. Use it once the regular session has ended.
    last_day = dt.datetime.fromtimestamp(timestamps[-1] + tz_offset, dt.timezone.utc).date().isoformat() if timestamps else None
    market_time = meta.get("regularMarketTime")
    session_end = (meta.get("currentTradingPeriod") or {}).get("regular", {}).get("end")
    if (closes and closes[-1] is None and last_day and last_day <= on_or_before and (best is None or last_day > best[0])
            and meta.get("regularMarketPrice") and market_time and session_end and market_time >= session_end
            and dt.datetime.fromtimestamp(market_time + tz_offset, dt.timezone.utc).date().isoformat() == last_day):
        best = (last_day, meta["regularMarketPrice"])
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


def yahoo_close(symbol: str, on_or_before: str) -> Quote:
    return _yahoo("query1", symbol, on_or_before)


def yahoo_close_alt(symbol: str, on_or_before: str) -> Quote:
    """Same data from Yahoo's second host, which can sit in a different rate-limit bucket."""
    return _yahoo("query2", symbol, on_or_before)


PROVIDERS = [yahoo_close, yahoo_close_alt]


def close(symbol: str, on_or_before: str) -> Quote:
    errors = []
    for provider in PROVIDERS:
        try:
            return provider(symbol, on_or_before)
        except Exception as exc:
            errors.append(f"{provider.__name__}: {exc}")
    raise LookupError("; ".join(errors))
