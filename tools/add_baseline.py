"""Append a cited holdings baseline to a registry entry.

    python tools/add_baseline.py SLUG "Founder" CLASS SHARES AS_OF URL "TITLE" ["NOTE"]
"""
import sys
from pathlib import Path

import yaml

slug, founder, cls, shares, as_of, url, title = sys.argv[1:8]
note = sys.argv[8] if len(sys.argv) > 8 else None
path = Path(__file__).resolve().parent.parent / "registry" / "companies" / f"{slug}.yaml"
entry = yaml.safe_load(path.read_text())
item = {"founder": founder, "class": cls, "shares": int(shares.replace(",", "")), "as_of": as_of,
        "source": {"title": title, "url": url}}
if note:
    item["note"] = note
base = [b for b in entry.get("holdings_baseline", []) if not (b["founder"] == founder and b["class"] == cls)]
entry["holdings_baseline"] = base + [item]
path.write_text(yaml.safe_dump(entry, sort_keys=False, allow_unicode=True, width=110))
print(f"{slug}: {founder} {cls} = {item['shares']:,} as of {as_of}")
