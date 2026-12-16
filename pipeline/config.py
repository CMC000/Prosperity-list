"""Paths and runtime settings."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_DIR = ROOT / "registry" / "companies"
SCHEMA_PATH = ROOT / "schema" / "company.schema.json"
DATA_DIR = ROOT / "data"
HISTORY_DIR = DATA_DIR / "history"
CACHE_DIR = Path(os.environ.get("PROSPERITY_CACHE", ROOT / ".cache"))

# The SEC asks automated clients to identify themselves with a name and a
# contact address: https://www.sec.gov/os/accessing-edgar-data
# Collapse stray whitespace: a pasted secret with a trailing newline makes `requests` reject the header.
SEC_USER_AGENT = " ".join(os.environ.get("SEC_USER_AGENT", "").split())

# Thresholds used by validation (see METHODOLOGY.md, "Accuracy gates").
MAX_DAILY_MOVE = 0.25          # equity value move vs prior day that gets flagged
SHARES_STALE_DAYS = 135        # periodic filings arrive at least quarterly
HOLDINGS_STALE_DAYS = 550      # ~18 months
PRIVATE_STALE_DAYS = 550       # ~18 months
# A holding counts only if re-reported within this many days of the founder's newest
# filing for that share class. Older entries are usually the same trust under an older
# label, or an entity since dissolved; they are listed on the page but not added up.
HOLDING_WINDOW_DAYS = 180
FORM4_LOOKBACK = 1000          # most recent ownership filings scanned per owner
