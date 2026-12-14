"""Look up EDGAR CIKs by name (people or companies).

    python tools/find_cik.py "Zuckerberg Mark"
"""
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import http  # noqa: E402

for q in sys.argv[1:]:
    data = http.get_json("https://efts.sec.gov/LATEST/search-index?keysTyped=" + urllib.parse.quote(q))
    print(f"# {q}")
    for h in data["hits"]["hits"][:8]:
        print(f"  {h['_id']:>10}  {h['_source']['entity']}")
