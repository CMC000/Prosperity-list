"""Show what the pipeline will see for an issuer: name, tickers, cover-page share
classes (XBRL members) and the most active insiders.

    python tools/inspect_issuer.py TSLA NFLX ...      (tickers or CIKs)
"""
import collections
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import http  # noqa: E402
from pipeline.providers import sec  # noqa: E402


def ticker_map():
    data = http.get_json("https://www.sec.gov/files/company_tickers.json", ttl=86400)
    return {v["ticker"]: str(v["cik_str"]) for v in data.values()}


def main():
    tmap = None
    for arg in sys.argv[1:]:
        cik = arg
        if not arg.isdigit():
            tmap = tmap or ticker_map()
            cik = tmap.get(arg.upper())
            if not cik:
                print(f"## {arg}: unknown ticker"); continue
        sub = http.get_json(sec.SUBMISSIONS.format(cik=sec.pad_cik(cik)))
        print(f"## {arg}  cik={cik}  {sub['name']}  tickers={sub.get('tickers')}")
        rep = sec.latest_shares_report(cik)
        if rep:
            print(f"   {rep.filing.form} {rep.filing.filing_date}")
            for c in rep.counts:
                print(f"   member={c.member}  shares={c.shares:,}  as_of={c.as_of}")
        else:
            print("   no cover-page share data")
        owners = collections.Counter(); names = {}; titles = collections.Counter()
        for f in sec.recent_filings(cik, sec.OWNERSHIP_FORMS)[:120]:
            try:
                root = ET.fromstring(http.get_bytes(f.file_url(f.primary_document.rsplit('/', 1)[-1]), ttl=None))
            except Exception:
                continue
            for o in root.findall("reportingOwner"):
                c = (o.findtext("reportingOwnerId/rptOwnerCik") or "").strip()
                owners[c] += 1
                names[c] = (o.findtext("reportingOwnerId/rptOwnerName") or "").strip() + " | " + \
                    (o.findtext("reportingOwnerRelationship/officerTitle") or "").strip()
            for t in root.iter("securityTitle"):
                titles[(t.findtext("value") or "").strip()] += 1
        for c, n in owners.most_common(10):
            print(f"   owner {c:>8} x{n:<3} {names[c]}")
        print("   titles:", [t for t, _ in titles.most_common(8)])


if __name__ == "__main__":
    main()
