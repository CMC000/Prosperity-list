"""Resolve how many shares each founder owns.

Two sources, the newer wins per founder and share class:
1. Automated: the founder's own Forms 3/4/5 on EDGAR. For every distinct
   holding (share class x direct/indirect x nature such as "By Trust") we take
   the most recently reported "shares owned following transaction".
2. Baseline: a figure from a proxy statement, 13D/G, annual report or other
   document recorded by hand in the registry with its source.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

from . import config
from .providers import sec


def _days_between(a: str, b: str) -> int:
    try:
        return abs((dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days)
    except ValueError:
        return 10**6


@dataclass
class Position:
    founder: str
    share_class: str
    shares: float
    as_of: str
    method: str                     # "form4" | "baseline"
    source: dict
    detail: list[dict] = field(default_factory=list)
    note: str = ""
    estimate: bool = False


# Shares a founder has given to a charity were given away: they count toward
# "others", not the founder. Matched against the nature of indirect ownership.
CHARITABLE = re.compile(r"\bfoundation\b|biohub|charit|endowment|donor.advised|\bdaf\b", re.I)


def class_for_title(title: str, classes: list[dict]) -> str | None:
    t = title.lower()
    for cls in classes:
        for pattern in cls.get("form4_titles", []):
            if re.search(pattern, t):
                return cls["key"]
    return None


def positions_from_docs(founder: str, docs: list[sec.OwnershipDoc], classes: list[dict],
                        seen_accessions: set[str], unmatched: set[str],
                        charitable: re.Pattern = CHARITABLE) -> list[Position]:
    latest: dict[tuple, tuple] = {}
    for doc in docs:
        if doc.filing.accession in seen_accessions:
            continue  # joint filing already counted under another founder
        for row in doc.rows:
            cls = class_for_title(row.title, classes)
            if cls is None:
                unmatched.add(row.title)
                continue
            key = (cls, row.direct, "" if row.direct else sec.normalize_nature(row.nature))
            rank = (row.date, doc.filing.filing_date, doc.filing.accession, row.order)
            if key not in latest or rank > latest[key][0]:
                latest[key] = (rank, row, doc)
    for doc in docs:
        seen_accessions.add(doc.filing.accession)

    newest_by_class: dict[str, str] = {}
    for (cls, _, _), (rank, row, doc) in latest.items():
        newest_by_class[cls] = max(newest_by_class.get(cls, ""), row.date)

    by_class: dict[str, Position] = {}
    for (cls, direct, nature), (rank, row, doc) in sorted(latest.items(), key=lambda kv: kv[1][0], reverse=True):
        pos = by_class.get(cls)
        if pos is None:
            pos = by_class[cls] = Position(founder=founder, share_class=cls, shares=0, as_of="",
                                           method="form4", source={})
        given_away = (not direct) and bool(charitable.search(row.nature or ""))
        stale = _days_between(row.date, newest_by_class[cls]) > config.HOLDING_WINDOW_DAYS
        excluded = "charitable entity" if given_away else (
            f"not re-reported within {config.HOLDING_WINDOW_DAYS} days of the newest filing" if stale else None)
        if not excluded:
            pos.shares += row.shares_after
        if row.shares_after:
            pos.detail.append({
                "holding": "Direct" if direct else (row.nature or "Indirect"),
                "shares": row.shares_after,
                "reported": row.date,
                "filing": doc.filing.index_url,
                "excluded": excluded,
            })
    for pos in by_class.values():
        dropped = sum(d["shares"] for d in pos.detail if d["excluded"] and d["excluded"].startswith("not re-reported"))
        if dropped and dropped > 0.05 * max(pos.shares, 1):
            pos.note = (f"{dropped:,.0f} shares in older holdings were not re-reported recently and are not counted; "
                        "check the latest proxy statement.")
        newest = max(docs, key=lambda d: (d.period, d.filing.filing_date))
        pos.as_of = newest.period
        pos.source = {
            "title": f"SEC Form {newest.filing.form} filed {newest.filing.filing_date} (latest of {len(docs)} ownership filings)",
            "url": newest.filing.index_url,
        }
    return list(by_class.values())


def charitable_for(entry: dict) -> re.Pattern:
    if entry.get("charitable_natures"):
        return re.compile(CHARITABLE.pattern + "|" + "|".join(entry["charitable_natures"]), re.I)
    return CHARITABLE


def roll_forward(base: Position, docs: list[sec.OwnershipDoc], classes: list[dict],
                 charitable: re.Pattern) -> Position:
    """Baseline shares + every acquisition/disposition reported after the baseline date."""
    delta, applied, newest, seen = 0.0, [], base.as_of, set()
    for doc in docs:
        if doc.filing.accession in seen:
            continue
        seen.add(doc.filing.accession)
        for row in doc.rows:
            if not row.tx_shares or row.date <= base.as_of:
                continue
            if class_for_title(row.title, classes) != base.share_class:
                continue
            if not row.direct and charitable.search(row.nature or ""):
                continue  # movements inside a charity's account are not the founder's
            delta += row.tx_shares
            newest = max(newest, row.date)
            applied.append({"holding": f"{'Acquired' if row.tx_shares > 0 else 'Disposed'} ({row.tx_code or '?'}): "
                                       f"{'Direct' if row.direct else row.nature}",
                            "shares": row.tx_shares, "reported": row.date,
                            "filing": doc.filing.index_url, "excluded": None})
    if not applied:
        return base
    rolled = Position(founder=base.founder, share_class=base.share_class, shares=max(base.shares + delta, 0),
                      as_of=newest, method="baseline+form4", source=base.source,
                      note=(base.note + " " if base.note else "") +
                      f"Rolled forward from {base.as_of} with {len(applied)} later Form 4 transactions "
                      f"({delta:+,.0f} shares).", estimate=base.estimate)
    rolled.detail = [{"holding": f"Baseline ({base.as_of})", "shares": base.shares, "reported": base.as_of,
                      "filing": base.source["url"], "excluded": None}] + sorted(applied, key=lambda d: d["reported"])
    return rolled


def resolve(entry: dict, fetch_docs=sec.ownership_docs) -> tuple[list[Position], list[str]]:
    """Return the chosen positions for every founder plus any warnings."""
    warnings: list[str] = []
    classes = entry["classes"]
    labels = {c["key"]: c["label"] for c in classes}
    seen: set[str] = set()
    unmatched: set[str] = set()
    chosen: list[Position] = []

    for founder in entry["founders"]:
        name = founder["name"]
        auto: dict[str, Position] = {}
        docs: list[sec.OwnershipDoc] = []
        for owner_cik in founder.get("owner_ciks", []):
            try:
                docs.extend(fetch_docs(owner_cik, entry["cik"]))
            except Exception as exc:  # network or parse failure: fall back to baseline
                warnings.append(f"{name}: could not read ownership filings for CIK {owner_cik} ({exc})")
        if docs:
            for pos in positions_from_docs(name, docs, classes, seen, unmatched, charitable_for(entry)):
                auto[pos.share_class] = pos

        baseline: dict[str, Position] = {}
        for b in entry.get("holdings_baseline", []):
            if b["founder"] != name:
                continue
            baseline[b["class"]] = Position(
                founder=name, share_class=b["class"], shares=b["shares"], as_of=str(b["as_of"]),
                method="baseline", source=b["source"], note=b.get("note", ""),
                estimate=b.get("estimate", False))

        for cls in sorted(set(auto) | set(baseline)):
            a, b = auto.get(cls), baseline.get(cls)
            if b is None:
                pick = a
            else:
                # A proxy-statement baseline is a complete count, while Forms 4 often omit
                # holdings that did not trade. Roll the baseline forward with every
                # transaction reported after its date instead of re-adding holdings.
                pick = roll_forward(b, docs, classes, charitable_for(entry))
            chosen.append(pick)
            if pick.method == "form4" and pick.note:
                warnings.append(f"{name} ({labels.get(cls, cls)}): {pick.note}")
            if pick.estimate:
                warnings.append(f"{name}'s {labels.get(cls, cls)} holding is an estimate: {pick.note}")
        if founder.get("owner_ciks") and not docs and not baseline:
            warnings.append(f"{name}: no ownership filings found and no baseline")

    unmatched = {t for t in unmatched if not re.search(r"preferred|performance|restricted|rsu|phantom", t, re.I)}
    if unmatched:
        warnings.append("Security titles not matched to a share class (ignored): " + "; ".join(sorted(unmatched)[:6]))
    return chosen, warnings
