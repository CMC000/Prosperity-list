"""SEC EDGAR: periodic-report share counts and insider ownership filings.

All data here is public domain U.S. government data.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from .. import config, http

SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik}.json"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{name}"
FILING_INDEX = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/index.json"
FILING_PAGE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{acc_dash}-index.htm"

PERIODIC_FORMS = ("10-K", "10-Q", "20-F", "40-F")
OWNERSHIP_FORMS = ("3", "4", "5", "3/A", "4/A", "5/A")


def pad_cik(cik: str | int) -> str:
    return str(int(cik)).zfill(10)


@dataclass
class Filing:
    cik: str
    form: str
    accession: str
    filing_date: str
    report_date: str
    primary_document: str

    @property
    def acc_nodash(self) -> str:
        return self.accession.replace("-", "")

    @property
    def index_url(self) -> str:
        return FILING_PAGE.format(cik=int(self.cik), acc=self.acc_nodash, acc_dash=self.accession)

    def file_url(self, name: str) -> str:
        return ARCHIVE.format(cik=int(self.cik), acc=self.acc_nodash, name=name)


def recent_filings(cik: str, forms: tuple[str, ...]) -> list[Filing]:
    """Filings of the given form types, newest first."""
    data = http.get_json(SUBMISSIONS.format(cik=pad_cik(cik)))
    recent = data["filings"]["recent"]
    out = []
    for i, form in enumerate(recent["form"]):
        if form in forms:
            out.append(Filing(
                cik=cik,
                form=form,
                accession=recent["accessionNumber"][i],
                filing_date=recent["filingDate"][i],
                report_date=recent["reportDate"][i],
                primary_document=recent["primaryDocument"][i],
            ))
    return out


# --------------------------------------------------------------------------
# Shares outstanding from the cover page of the latest periodic report (XBRL)
# --------------------------------------------------------------------------

@dataclass
class ShareCount:
    member: str | None      # e.g. "us-gaap:CommonClassAMember"; None = undivided
    shares: int
    as_of: str              # cover-page date


@dataclass
class SharesReport:
    filing: Filing
    counts: list[ShareCount] = field(default_factory=list)

    @property
    def source(self) -> dict:
        return {
            "title": f"{self.filing.form} filed {self.filing.filing_date} (cover page)",
            "url": self.filing.index_url,
        }


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_cover_shares(xml_bytes: bytes) -> list[ShareCount]:
    """Extract dei:EntityCommonStockSharesOutstanding facts with their class member."""
    root = ET.fromstring(xml_bytes)
    contexts: dict[str, tuple[str | None, str]] = {}
    for ctx in root:
        if _local(ctx.tag) != "context":
            continue
        member = None
        instant = ""
        for el in ctx.iter():
            name = _local(el.tag)
            if name == "explicitMember" and el.get("dimension", "").endswith("StatementClassOfStockAxis"):
                member = (el.text or "").strip()
            elif name == "explicitMember":
                member = member or f"{el.get('dimension')}={(el.text or '').strip()}"
            elif name == "instant":
                instant = (el.text or "").strip()
        contexts[ctx.get("id")] = (member, instant)
    counts = []
    for el in root:
        if _local(el.tag) == "EntityCommonStockSharesOutstanding" and "xbrl.sec.gov/dei" in el.tag:
            member, instant = contexts.get(el.get("contextRef"), (None, ""))
            try:
                shares = int(float((el.text or "").strip()))
            except ValueError:
                continue
            counts.append(ShareCount(member=member, shares=shares, as_of=instant))
    return counts


def _instance_name(filing: Filing) -> str | None:
    idx = http.get_json(FILING_INDEX.format(cik=int(filing.cik), acc=filing.acc_nodash), ttl=None)
    names = [item["name"] for item in idx["directory"]["item"]]
    for name in names:
        if name.endswith("_htm.xml"):
            return name
    skip = ("_cal.xml", "_def.xml", "_lab.xml", "_pre.xml", "FilingSummary.xml")
    for name in names:
        if name.endswith(".xml") and not name.endswith(skip):
            return name
    return None


def latest_shares_report(cik: str) -> SharesReport | None:
    """Share counts from the newest 10-K/10-Q/20-F/40-F that carries them."""
    for filing in recent_filings(cik, PERIODIC_FORMS)[:3]:
        name = _instance_name(filing)
        if not name:
            continue
        counts = parse_cover_shares(http.get_bytes(filing.file_url(name), ttl=None))
        if counts:
            return SharesReport(filing=filing, counts=counts)
    return None


# --------------------------------------------------------------------------
# Insider ownership filings (Forms 3, 4, 5)
# --------------------------------------------------------------------------

@dataclass
class OwnershipRow:
    title: str
    date: str               # transaction date, or period of report for holdings
    shares_after: float
    direct: bool
    nature: str             # nature of indirect ownership ("" for direct)
    order: int              # position within the document
    tx_shares: float = 0.0  # shares acquired (+) or disposed (-) by this transaction; 0 for holdings
    tx_code: str = ""       # SEC transaction code, e.g. S (sale), G (gift), M (option exercise)


@dataclass
class OwnershipDoc:
    filing: Filing
    issuer_cik: str
    period: str
    rows: list[OwnershipRow]


def _val(el: ET.Element | None, path: str) -> str:
    if el is None:
        return ""
    node = el.find(path)
    if node is None:
        return ""
    v = node.find("value")
    text = (v.text if v is not None else node.text) or ""
    return text.strip()


def parse_ownership_xml(xml_bytes: bytes, filing: Filing) -> OwnershipDoc:
    root = ET.fromstring(xml_bytes)
    issuer_cik = (root.findtext("issuer/issuerCik") or "").strip()
    period = (root.findtext("periodOfReport") or "").strip()
    footnotes = {fn.get("id"): " ".join((fn.text or "").split()) for fn in root.iter("footnote")}
    rows: list[OwnershipRow] = []
    # Table I holds ordinary shares. Table II also lists super-voting classes that are
    # reported as "convertible" (e.g. Meta Class B); holdings.py keeps only rows whose
    # title maps to a share class, so options and RSUs are never counted.
    all_rows = []
    for table_name in ("nonDerivativeTable", "derivativeTable"):
        table = root.find(table_name)
        if table is not None:
            all_rows += [(table_name == "derivativeTable", r) for r in table]
    if all_rows:
        for order, (derivative, row) in enumerate(all_rows):
            title = _val(row, "securityTitle")
            if derivative and DERIVATIVE_EXCLUDE.search(title):
                continue
            shares = _val(row, "postTransactionAmounts/sharesOwnedFollowingTransaction")
            if not shares:
                continue
            try:
                shares_f = float(shares)
            except ValueError:
                continue
            nature = _val(row, "ownershipNature/natureOfOwnership")
            nature_el = row.find("ownershipNature/natureOfOwnership")
            if is_generic_nature(nature) and nature_el is not None:
                # "See footnote" says nothing; the footnote names the holder.
                notes = [footnotes.get(f.get("id"), "") for f in nature_el.iter("footnoteId")]
                nature = (nature + ": " + " ".join(notes)).strip(": ")
            tx_shares = 0.0
            if row.tag.endswith("Transaction"):
                try:
                    amount = float(_val(row, "transactionAmounts/transactionShares") or 0)
                except ValueError:
                    amount = 0.0
                sign = -1 if _val(row, "transactionAmounts/transactionAcquiredDisposedCode") == "D" else 1
                tx_shares = sign * amount
            rows.append(OwnershipRow(
                tx_shares=tx_shares,
                tx_code=(row.findtext("transactionCoding/transactionCode") or "").strip(),
                title=title,
                date=_val(row, "transactionDate") or period,
                shares_after=shares_f,
                direct=_val(row, "ownershipNature/directOrIndirectOwnership") != "I",
                nature=nature,
                order=order,
            ))
    return OwnershipDoc(filing=filing, issuer_cik=issuer_cik, period=period, rows=rows)


def ownership_docs(owner_cik: str, issuer_cik: str) -> list[OwnershipDoc]:
    """All recent Forms 3/4/5 by one reporting owner about one issuer."""
    def load(filing: Filing) -> OwnershipDoc | None:
        name = filing.primary_document.rsplit("/", 1)[-1]
        if not name.lower().endswith(".xml"):
            return None
        try:
            return parse_ownership_xml(http.get_bytes(filing.file_url(name), ttl=None), filing)
        except (http.FetchError, ET.ParseError):
            return None

    filings = recent_filings(owner_cik, OWNERSHIP_FORMS)[: config.FORM4_LOOKBACK]
    with ThreadPoolExecutor(max_workers=6) as pool:   # the shared throttle keeps us under SEC limits
        loaded = list(pool.map(load, filings))
    return [d for d in loaded if d and d.issuer_cik and int(d.issuer_cik) == int(issuer_cik)]


DERIVATIVE_EXCLUDE = re.compile(r"option|unit|warrant|right|award|swap|forward|collar|note|debenture|phantom", re.I)

GENERIC_NATURES = {"", "see footnote", "see footnotes", "footnote", "by footnote", "indirect", "see note",
                   "see remarks", "see explanation of responses"}


def is_generic_nature(text: str) -> bool:
    return normalize_nature(text) in GENERIC_NATURES


def normalize_nature(text: str) -> str:
    """'By Trust (1)' and 'by trust' are the same holding."""
    text = re.sub(r"\(\s*\d+\s*\)|\[\d+\]|F\d+", " ", text or "")
    text = re.sub(r"[^a-z]+", " ", text.lower())   # drop share counts and dates
    return " ".join(text.split())[:90]
