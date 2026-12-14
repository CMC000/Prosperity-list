"""Print a founder's beneficial-ownership row and its footnote from an issuer's latest
proxy statement (DEF 14A), to record a cited holdings baseline.

    python tools/proxy_table.py 1315098 "David Baszucki"
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import http  # noqa: E402
from pipeline.providers import sec  # noqa: E402

FORMS = ("DEF 14A", "10-K/A", "424B4", "S-1")
cik, names = sys.argv[1], sys.argv[2:]
f = next(iter(sec.recent_filings(cik, FORMS)))
print(f"# {f.form} filed {f.filing_date}  {f.index_url}")
text = http.get_text(f.file_url(f.primary_document), ttl=None)
text = re.sub(r"[\s​]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))
for m in re.finditer(r"(?:beneficial ownership|ownership of (?:our|the) (?:capital|common) stock)[^.]{0,300}as of ([A-Z][a-z]+ \d{1,2}, \d{4})", text, re.I):
    print("table date:", m.group(1)); break
for name in names:
    for mm in re.finditer(re.escape(name) + r"\s*\((\d+)\)\s*\$?\s*[\d,]{5,}", text):
        k = mm.group(1)
        print(f"\n[row] {text[mm.start(): mm.start() + 160]}")
        fn = re.search(r"\(" + k + r"\)\s+(?=[A-Z])(?:(?!\(" + str(int(k) + 1) + r"\)\s+[A-Z]).){20,3500}", text[mm.end():])
        if fn:
            print(f"[footnote ({k})] {fn.group(0)[:3500]}")

# Compact itemization: every "N shares ..." clause in the ownership section that names the founder.
start = None
for name in names:
    mm = re.search(re.escape(name) + r"\s*\(?\d*\)?\s*[\d,]{5,}", text)
    if mm:
        start = mm.start() if start is None else min(start, mm.start())
if start is not None:
    section = text[start: start + 30000]
    print("\n== itemized ==")
    for name in names:
        last = name.split()[-1]
        for item in re.finditer(r"([\d,]{4,}) shares? (?:of [^;.]{0,40})?(?:[^;.]{0,220})", section):
            if last in item.group(0):
                print(f"  {name}: {item.group(0)[:230]}")
