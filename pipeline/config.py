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
SEC_USER_AGENT = os.environ.get("SEC_USER_AGENT", "")

# Thresholds used by validation (see METHODOLOGY.md, "Accuracy gates").
MAX_DAILY_MOVE = 0.25          # equity value move vs prior day that gets flagged
SHARES_STALE_DAYS = 135        # periodic filings arrive at least quarterly
HOLDINGS_STALE_DAYS = 550      # ~18 months
PRIVATE_STALE_DAYS = 550       # ~18 months
FORM4_LOOKBACK = 1000          # most recent ownership filings scanned per owner
