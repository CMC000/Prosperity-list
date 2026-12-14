"""Cross-check registry CIKs against the SEC's ticker -> CIK map.

    python tools/check_registry.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import http, registry  # noqa: E402

tmap = {v["ticker"]: str(v["cik_str"]) for v in
        http.get_json("https://www.sec.gov/files/company_tickers.json", ttl=86400).values()}
bad = 0
for e in registry.load():
    if e["status"] != "public":
        continue
    for c in e["classes"]:
        t = c.get("ticker")
        if t and t in tmap and tmap[t] != str(int(e["cik"])):
            print(f"MISMATCH {e['slug']}: {t} is CIK {tmap[t]}, registry has {e['cik']}"); bad += 1
        elif t and t not in tmap:
            print(f"note {e['slug']}: {t} not in SEC ticker map (foreign listing?)")
print("ok" if not bad else f"{bad} mismatches"); sys.exit(1 if bad else 0)
