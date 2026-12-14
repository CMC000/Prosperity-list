"""Resolve how many shares each founder owns.

Two sources, the newer wins per founder and share class:
1. Automated: the founder's own Forms 3/4/5 on EDGAR. For every distinct
   holding (share class x direct/indirect x nature such as "By Trust") we take
   the most recently reported "shares owned following transaction".
2. Baseline: a figure from a proxy statement, 13D/G, annual report or other
   document recorded by hand in the registry with its source.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .providers import sec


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

    by_class: dict[str, Position] = {}
    for (cls, direct, nature), (rank, row, doc) in latest.items():
        pos = by_class.get(cls)
        if pos is None:
            pos = by_class[cls] = Position(founder=founder, share_class=cls, shares=0, as_of="",
                                           method="form4", source={})
        given_away = (not direct) and bool(charitable.search(row.nature or ""))
        if not given_away:
            pos.shares += row.shares_after
        if row.shares_after or not given_away:
            pos.detail.append({
                "holding": "Direct" if direct else (row.nature or "Indirect"),
                "shares": row.shares_after,
                "reported": row.date,
                "filing": doc.filing.index_url,
                "excluded": "charitable entity" if given_away else None,
            })
    for pos in by_class.values():
        pos.detail = [d for d in pos.detail if d["shares"]] or pos.detail
        newest = max(docs, key=lambda d: (d.period, d.filing.filing_date))
        pos.as_of = newest.period
        pos.source = {
            "title": f"SEC Form {newest.filing.form} filed {newest.filing.filing_date} (latest of {len(docs)} ownership filings)",
            "url": newest.filing.index_url,
        }
    return list(by_class.values())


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
            charitable = CHARITABLE
            if entry.get("charitable_natures"):
                charitable = re.compile(CHARITABLE.pattern + "|" + "|".join(entry["charitable_natures"]), re.I)
            for pos in positions_from_docs(name, docs, classes, seen, unmatched, charitable):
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
            pick = a if (a and (not b or a.as_of >= b.as_of)) else b
            if a and b and a is pick and b.shares and abs(a.shares - b.shares) / b.shares > 0.25:
                warnings.append(
                    f"{name} {labels.get(cls, cls)}: filings show {a.shares:,.0f} shares vs baseline {b.shares:,.0f} "
                    f"(as of {b.as_of}); using filings")
            chosen.append(pick)
            if pick.estimate:
                warnings.append(f"{name}'s {labels.get(cls, cls)} holding is an estimate: {pick.note}")
        if founder.get("owner_ciks") and not docs and not baseline:
            warnings.append(f"{name}: no ownership filings found and no baseline")

    if unmatched:
        warnings.append("Unmapped security titles ignored: " + "; ".join(sorted(unmatched)[:6]))
    return chosen, warnings
