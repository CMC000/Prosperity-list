"""Turn registry entries + market data into ranked list rows."""
from __future__ import annotations

from dataclasses import asdict
from typing import Callable

from . import holdings as holdings_mod
from .providers import prices as prices_mod
from .providers import sec
from .providers.fx import FX, SOURCE as FX_SOURCE

# Yahoo quotes some markets in minor units.
MINOR_UNITS = {"GBp": ("GBP", 100), "GBX": ("GBP", 100), "ZAc": ("ZAR", 100), "ILA": ("ILS", 100)}


class Services:
    """Injectable data access so tests can run without the network."""

    def __init__(self, fx: FX | None = None,
                 quote: Callable = prices_mod.close,
                 shares_report: Callable = sec.latest_shares_report,
                 ownership_docs: Callable = sec.ownership_docs):
        self._fx = fx
        self.quote = quote
        self.shares_report = shares_report
        self.ownership_docs = ownership_docs

    @property
    def fx(self) -> FX:
        if self._fx is None:
            self._fx = FX()
        return self._fx


def _usd_price(quote, fx: FX) -> float:
    price, currency = quote.close, quote.currency
    if currency in MINOR_UNITS:
        currency, div = MINOR_UNITS[currency]
        price /= div
    return fx.to_usd(price, currency)


def _class_prices(entry: dict, date: str, svc: Services, flags: list) -> dict[str, dict]:
    """USD value of one share of every class."""
    out: dict[str, dict] = {}
    for cls in entry["classes"]:
        if cls.get("ticker"):
            try:
                q = svc.quote(cls["ticker"], date)
                per_share = _usd_price(q, svc.fx) / cls.get("listing_ratio", 1)
            except Exception as exc:
                # One bad lookup must not blank the whole entry; say exactly which class failed.
                flags.append({"level": "error", "text": f"No price for {cls['label']} ({cls['ticker']}): {exc}"})
                continue
            out[cls["key"]] = {"price": per_share, "price_date": q.date, "ticker": cls["ticker"],
                               "currency": q.currency, "source": q.source}
            if q.currency != "USD":
                out[cls["key"]]["fx_source"] = FX_SOURCE
    for cls in entry["classes"]:
        if cls.get("priced_as"):
            if cls["priced_as"] not in out:
                continue   # its listed class had no price; that failure is already flagged
            base = out[cls["priced_as"]]
            out[cls["key"]] = {**base, "ticker": None,
                               "price": base["price"] * cls.get("conversion_ratio", 1),
                               "priced_as": cls["priced_as"]}
    return out


def _class_shares(entry: dict, svc: Services, flags: list) -> dict[str, dict]:
    out: dict[str, dict] = {}
    report = None
    try:
        report = svc.shares_report(entry["cik"])
    except Exception as exc:
        flags.append({"level": "error", "text": f"Could not read the latest periodic report from the SEC: {exc}"})
    if report:
        for cls in entry["classes"]:
            if "xbrl_member" not in cls:
                continue
            matches = [c for c in report.counts if c.member == cls["xbrl_member"]]
            if matches:
                out[cls["key"]] = {"shares": sum(m.shares for m in matches), "as_of": matches[0].as_of,
                                   "source": report.source, "method": "xbrl"}
    for adj in entry.get("shares_adjustments", []):
        cur = out.get(adj["class"])
        if cur is not None:
            cur["shares"] -= adj["shares"]
            cur["adjustment"] = {"shares": -adj["shares"], "note": adj["note"], "source": adj["source"]}
    for ov in entry.get("shares_override", []):
        cur = out.get(ov["class"])
        if cur is None or str(ov["as_of"]) > cur["as_of"]:
            out[ov["class"]] = {"shares": ov["shares"], "as_of": str(ov["as_of"]),
                                "source": ov["source"], "method": "manual"}
    return out


def compute_public(entry: dict, date: str, svc: Services) -> dict:
    flags: list[dict] = []
    prices = _class_prices(entry, date, svc, flags)
    shares = _class_shares(entry, svc, flags)

    classes, equity = [], 0.0
    for cls in entry["classes"]:
        key = cls["key"]
        if key not in shares:
            if not any(f["text"].startswith("Could not read the latest periodic report") for f in flags):
                flags.append({"level": "error", "text": f"No shares outstanding for class '{cls['label']}'"})
            continue
        if key not in prices:
            continue   # price lookup failed; the reason is already flagged
        value = shares[key]["shares"] * prices[key]["price"]
        equity += value
        classes.append({"key": key, "label": cls["label"], **prices[key],
                        "shares": shares[key]["shares"], "shares_as_of": shares[key]["as_of"],
                        "shares_source": shares[key]["source"], "shares_method": shares[key]["method"],
                        "shares_adjustment": shares[key].get("adjustment"),
                        "value_usd": value})

    positions, warnings = holdings_mod.resolve(entry, svc.ownership_docs)
    flags += [{"level": "warning", "text": w} for w in warnings]
    founder_value = 0.0
    holdings = []
    labels = {c["key"]: c["label"] for c in entry["classes"]}
    outstanding = {c["key"]: c["shares"] for c in classes}
    by_class: dict[str, float] = {}
    for pos in positions:
        by_class[pos.share_class] = by_class.get(pos.share_class, 0) + pos.shares
    for key, total in by_class.items():
        if key in outstanding and total > outstanding[key] * 1.0001:
            flags.append({"level": "warning", "text":
                f"Founders' {labels[key]} ({total:,.0f}) exceeds shares outstanding ({outstanding[key]:,.0f}); "
                "capped at shares outstanding"})
            for pos in positions:
                if pos.share_class == key:
                    pos.shares *= outstanding[key] / total
    for pos in positions:
        if pos.share_class not in prices or pos.shares <= 0:
            continue  # zero positions are kept out of the table (their filings remain cited in detail)
        value = pos.shares * prices[pos.share_class]["price"]
        founder_value += value
        holdings.append({**asdict(pos), "class_label": labels[pos.share_class], "value_usd": value})

    price_dates = sorted({c["price_date"] for c in classes})
    return {
        "equity_value_usd": equity,
        "founders_value_usd": founder_value,
        "classes": classes,
        "holdings": holdings,
        "price_date": price_dates[-1] if price_dates else None,
        "flags": flags,
    }


def compute_private(entry: dict, date: str, svc: Services) -> dict:
    flags: list[dict] = []
    vals = sorted((v for v in entry["valuations"] if str(v["date"]) <= date), key=lambda v: str(v["date"]))
    if not vals:
        return {"equity_value_usd": 0, "founders_value_usd": 0, "flags": [
            {"level": "error", "text": "No valuation on or before this date"}]}
    v = vals[-1]
    equity = svc.fx.to_usd(v["value"], v["currency"])
    stakes = [s for s in entry["founder_stakes"] if str(s["as_of"]) <= date]
    fraction = sum(s["fraction"] for s in stakes)
    grades = sorted([v["confidence"]] + [s["confidence"] for s in stakes])
    return {
        "equity_value_usd": equity,
        "founders_value_usd": equity * fraction,
        "valuation": {**v, "date": str(v["date"]), "value_usd": equity},
        "valuation_history": [{**x, "date": str(x["date"])} for x in vals],
        "stakes": [{**s, "as_of": str(s["as_of"]), "value_usd": equity * s["fraction"]} for s in stakes],
        "confidence": grades[-1],  # weakest link
        "price_date": None,
        "flags": flags,
    }


def compute_entry(entry: dict, date: str, svc: Services) -> dict:
    base = {
        "slug": entry["slug"],
        "company": entry["company"],
        "status": entry["status"],
        "country": entry["country"],
        "sector": entry.get("sector", ""),
        "founded": entry["founded"],
        "description": entry.get("description", ""),
        "notes": entry.get("notes", ""),
        "founders": [{"name": f["name"], "deceased": f.get("deceased", False)} for f in entry["founders"]],
        "founder_source": entry["founder_source"],
    }
    try:
        body = (compute_public if entry["status"] == "public" else compute_private)(entry, date, svc)
    except Exception as exc:
        body = {"equity_value_usd": 0, "founders_value_usd": 0,
                "flags": [{"level": "error", "text": f"Computation failed: {exc}"}]}
    eq, fv = body["equity_value_usd"], body["founders_value_usd"]
    body["others_value_usd"] = eq - fv
    body["founders_pct"] = fv / eq if eq else None
    body["others_pct"] = (eq - fv) / eq if eq else None
    return {**base, **body}


def rank(rows: list[dict]) -> list[dict]:
    ok = [r for r in rows if not any(f["level"] == "error" for f in r["flags"])]
    ok.sort(key=lambda r: r["others_value_usd"], reverse=True)
    for i, r in enumerate(ok, 1):
        r["rank"] = i
    return ok
