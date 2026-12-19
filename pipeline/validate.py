"""Accuracy gates applied before anything is published."""
from __future__ import annotations

import datetime as dt

from . import config


def _days(a: str, b: str) -> int:
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def check_row(row: dict, date: str, previous: dict | None) -> None:
    flags = row["flags"]
    err = lambda t: flags.append({"level": "error", "text": t})
    warn = lambda t: flags.append({"level": "warning", "text": t})

    eq, fv = row["equity_value_usd"], row["founders_value_usd"]
    if eq <= 0:
        err("Equity value is not positive")
        return
    if fv < 0 or fv > eq * 1.0001:
        err(f"Founders' stake outside 0-100% ({fv / eq:.1%})")
    if not row.get("founder_source", {}).get("url"):
        err("Missing source for who the founders are")

    if row["status"] == "public":
        for c in row.get("classes", []):
            if not c.get("shares_source", {}).get("url") or not c.get("source", {}).get("url"):
                err(f"Class {c['label']} lacks a source")
            if c.get("price_date") and _days(c["price_date"], date) > 4:
                err(f"Price for {c['label']} is from {c['price_date']}, more than 4 days before {date}")
            elif c.get("price_date") and c["price_date"] < date:
                warn(f"Price for {c['label']} is from {c['price_date']}, behind the {date} session")
            if c.get("shares_as_of") and _days(c["shares_as_of"], date) > config.SHARES_STALE_DAYS:
                warn(f"Share count for {c['label']} is from {c['shares_as_of']}")
        if not row.get("holdings"):
            warn("No founder holdings on record: treated as 0%")
        for h in row.get("holdings", []):
            if h["as_of"] and _days(h["as_of"], date) > config.HOLDINGS_STALE_DAYS:
                warn(f"{h['founder']}'s holdings were last reported {h['as_of']}")
    else:
        v = row.get("valuation", {})
        if v and _days(v["date"], date) > config.PRIVATE_STALE_DAYS:
            warn(f"Latest valuation is from {v['date']} (stale)")

    if previous and previous.get("equity_value_usd"):
        move = eq / previous["equity_value_usd"] - 1
        if abs(move) > config.MAX_DAILY_MOVE:
            warn(f"Equity value moved {move:+.0%} since {previous.get('as_of', 'last run')}: review")


def has_error(row: dict) -> bool:
    return any(f["level"] == "error" for f in row["flags"])
