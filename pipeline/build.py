"""Daily build: registry + market data -> data/latest.json and history.

    python -m pipeline.build                 # today's close (New York date)
    python -m pipeline.build --date 2026-12-11 --force
    python -m pipeline.build --only amazon --dry-run
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import sys
from zoneinfo import ZoneInfo

import holidays

from . import compute, config, registry, validate

METHODOLOGY_VERSION = "1.0"
MAX_ERROR_SHARE = 0.2   # more failures than this blocks publishing


def is_trading_day(day: dt.date) -> bool:
    return day.weekday() < 5 and day not in holidays.financial_holidays("NYSE", years=day.year)


def last_completed_session(now_ny: dt.datetime) -> dt.date:
    """The newest NYSE session whose close is final: today after 16:30 ET, else the previous trading day."""
    day = now_ny.date()
    if is_trading_day(day) and now_ny.time() >= dt.time(16, 30):
        return day
    day -= dt.timedelta(days=1)
    while not is_trading_day(day):
        day -= dt.timedelta(days=1)
    return day


def _read(path):
    return json.loads(path.read_text()) if path.exists() else None


def build_series() -> dict:
    series: dict[str, list] = {}
    for path in sorted(config.HISTORY_DIR.glob("*.json")):
        snap = json.loads(path.read_text())
        for e in snap["entries"]:
            series.setdefault(e["slug"], []).append([snap["as_of"], round(e["others"]), e["rank"]])
    return series


def run(date: str, only: list[str] | None, svc: compute.Services, write: bool = True) -> int:
    entries = registry.load()
    if only:
        entries = [e for e in entries if e["slug"] in only]
    prev = _read(config.DATA_DIR / "latest.json")
    if prev and prev.get("as_of", "") >= date:
        # Re-running a day (or backfilling): compare with the last snapshot before it.
        earlier = sorted(p for p in config.HISTORY_DIR.glob("*.json") if p.stem < date)
        prev = None
        if earlier:
            snap = json.loads(earlier[-1].read_text())
            prev = {"as_of": snap["as_of"], "entries": [
                {"slug": e["slug"], "others_value_usd": e["others"], "equity_value_usd": e["equity"],
                 "founders_value_usd": e["founders"], "flags": []} for e in snap["entries"]]}
    prev_rows = {r["slug"]: r for r in (prev or {}).get("entries", [])}

    rows, carried, excluded = [], [], []
    for entry in entries:
        print(f"  {entry['slug']}", file=sys.stderr)
        row = compute.compute_entry(entry, date, svc)
        previous = prev_rows.get(row["slug"])
        if previous:
            previous = {**previous, "as_of": prev.get("as_of")}
        if not validate.has_error(row):
            validate.check_row(row, date, previous)
        if validate.has_error(row):
            reasons = [f["text"] for f in row["flags"] if f["level"] == "error"]
            if previous and not only and "company" in prev_rows[row["slug"]]:
                old = {**prev_rows[row["slug"]]}
                old["flags"] = [f for f in old["flags"] if f["level"] != "error"] + [
                    {"level": "warning", "text": f"Carried forward from {prev['as_of']}: " + "; ".join(reasons)}]
                old["carried_forward"] = True
                rows.append(old)
                carried.append((row["slug"], reasons))
            else:
                excluded.append({"slug": row["slug"], "company": row["company"], "reasons": reasons})
            continue
        row["change_1d_usd"] = (row["others_value_usd"] - previous["others_value_usd"]) if previous else None
        rows.append(row)

    ranked = compute.rank(rows)
    failures = len(carried) + len(excluded)
    for x in excluded:
        print(f"EXCLUDED {x['slug']}: {'; '.join(x['reasons'])}", file=sys.stderr)
    for slug, reasons in carried:
        print(f"CARRIED FORWARD {slug}: {'; '.join(reasons)}", file=sys.stderr)

    # "As of" must be the day the prices are from, which can lag the requested session if a feed is late.
    price_days = collections.Counter(r["price_date"] for r in ranked if r.get("price_date"))
    as_of = price_days.most_common(1)[0][0] if price_days else date
    if as_of != date:
        print(f"NOTE: prices are from {as_of}, not the requested session {date}", file=sys.stderr)
    out = {
        "as_of": as_of,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "methodology_version": METHODOLOGY_VERSION,
        "totals": {
            "count": len(ranked),
            "others_value_usd": sum(r["others_value_usd"] for r in ranked),
            "equity_value_usd": sum(r["equity_value_usd"] for r in ranked),
            "founders_value_usd": sum(r["founders_value_usd"] for r in ranked),
        },
        "entries": ranked,
        "excluded": excluded,
    }
    if entries and failures / len(entries) > MAX_ERROR_SHARE:
        print(f"BLOCKED: {failures}/{len(entries)} entries failed validation; not publishing.", file=sys.stderr)
        return 2
    if not write:
        print(json.dumps(out, indent=2, default=str))
        return 0

    config.HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    (config.DATA_DIR / "latest.json").write_text(json.dumps(out, indent=1, default=str))
    snapshot = {"as_of": as_of, "entries": [
        {"slug": r["slug"], "rank": r["rank"], "others": r["others_value_usd"],
         "equity": r["equity_value_usd"], "founders": r["founders_value_usd"]} for r in ranked]}
    (config.HISTORY_DIR / f"{as_of}.json").write_text(json.dumps(snapshot, indent=1))
    (config.DATA_DIR / "series.json").write_text(json.dumps(build_series()))
    print(f"Wrote {len(ranked)} entries for {as_of}", file=sys.stderr)
    return 0


def preflight(date: str) -> list[str]:
    """One live request to each data source, so a bad setup fails in seconds with a clear reason."""
    from . import http
    from .providers import prices

    problems = []
    try:
        http.get_bytes("https://data.sec.gov/submissions/CIK0001018724.json", ttl=0, retries=2)
    except Exception as exc:
        problems.append(f"SEC EDGAR is not reachable: {exc}\n    (SEC_USER_AGENT has {len(config.SEC_USER_AGENT)} "
                        "characters. It must be one line with a contact email, e.g. 'Prosperity List you@example.org'.)")
    try:
        prices.close("AMZN", date)
    except Exception as exc:
        problems.append(f"Prices are not reachable: {exc}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD (default: today in New York)")
    ap.add_argument("--force", action="store_true", help="run even if markets were closed")
    ap.add_argument("--only", nargs="*", help="limit to these slugs (implies --dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="print JSON instead of writing files")
    args = ap.parse_args(argv)

    date = args.date or last_completed_session(dt.datetime.now(ZoneInfo("America/New_York"))).isoformat()
    if not args.force and not is_trading_day(dt.date.fromisoformat(date)):
        print(f"{date} is not an NYSE trading day; nothing to do.", file=sys.stderr)
        return 0
    problems = preflight(date)
    if problems:
        print("PREFLIGHT FAILED, nothing was computed:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 3
    write = not (args.dry_run or args.only)
    return run(date, args.only, compute.Services(), write=write)


if __name__ == "__main__":
    sys.exit(main())
