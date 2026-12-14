"""List insiders who file ownership reports about an issuer, to find founder CIKs.

    SEC_USER_AGENT="..." python tools/discover_owners.py 0001018724 [--limit 300]
"""
from __future__ import annotations

import argparse
import collections
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import http  # noqa: E402
from pipeline.providers import sec  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("issuer_cik")
    ap.add_argument("--limit", type=int, default=150)
    args = ap.parse_args()
    seen = collections.Counter()
    titles = collections.Counter()
    info = {}
    for f in sec.recent_filings(args.issuer_cik, sec.OWNERSHIP_FORMS)[: args.limit]:
        name = f.primary_document.rsplit("/", 1)[-1]
        try:
            root = ET.fromstring(http.get_bytes(f.file_url(name), ttl=None))
        except Exception:
            continue
        for owner in root.findall("reportingOwner"):
            cik = (owner.findtext("reportingOwnerId/rptOwnerCik") or "").strip()
            info[cik] = ((owner.findtext("reportingOwnerId/rptOwnerName") or "").strip(),
                         (owner.findtext("reportingOwnerRelationship/officerTitle") or "").strip(),
                         (owner.findtext("reportingOwnerRelationship/isTenPercentOwner") or "").strip())
            seen[cik] += 1
        for t in root.iter("securityTitle"):
            titles[(t.findtext("value") or "").strip()] += 1
    for cik, n in seen.most_common():
        name, title, ten = info[cik]
        print(f"{cik}  {n:4d}  {name:40s} {title} {'10%' if ten in ('1', 'true') else ''}")
    print("\nSecurity titles:", dict(titles.most_common(12)))


if __name__ == "__main__":
    main()
