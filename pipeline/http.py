"""HTTP access with a polite rate limit and an on-disk cache.

SEC EDGAR allows at most 10 requests per second and requires a declared
User-Agent. Archive documents (filings) never change once accepted, so they are
cached indefinitely; index endpoints are cached for a few hours.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any

import requests

from . import config

_last_request: dict[str, float] = {}
_lock = threading.Lock()
_local = threading.local()


def _session() -> requests.Session:
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
    return _local.session


class FetchError(RuntimeError):
    pass


def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode()).hexdigest()
    return config.CACHE_DIR / "http" / digest[:2] / digest


def _headers_for(url: str) -> dict[str, str]:
    if "sec.gov" in url:
        if not config.SEC_USER_AGENT:
            raise FetchError(
                "SEC_USER_AGENT is not set. The SEC requires a descriptive "
                "User-Agent such as 'Prosperity List admin@yourdomain.org'."
            )
        if "@" not in config.SEC_USER_AGENT:
            raise FetchError(
                "SEC_USER_AGENT must include a contact email, e.g. 'Prosperity List you@example.org'; "
                f"the value given is {len(config.SEC_USER_AGENT)} characters long and has no '@'."
            )
        return {"User-Agent": config.SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}
    if "finance.yahoo.com" in url:
        # Tested: Yahoo answers 429 to a browser-impersonating User-Agent but 200 to this honest one.
        return {"User-Agent": "Mozilla/5.0 (compatible; ProsperityList/0.1)",
                "Accept": "application/json,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9"}
    return {"User-Agent": "Mozilla/5.0 (compatible; ProsperityList/0.1)"}


def forget(url: str) -> None:
    """Drop a cached response, e.g. one that turned out to be unusable."""
    _cache_path(url).unlink(missing_ok=True)


def _throttle(url: str) -> None:
    """Space out request *starts* per host (shared across threads)."""
    host = url.split("/")[2]
    # SEC allows 10 requests/second. Yahoo has no published limit and punishes bursts, so go gently.
    min_gap = 0.125 if "sec.gov" in host else 0.6 if "yahoo" in host else 0.25
    with _lock:
        now = time.monotonic()
        start = max(now, _last_request.get(host, 0) + min_gap)
        _last_request[host] = start
    if start > now:
        time.sleep(start - now)


def get_bytes(url: str, ttl: float | None = 6 * 3600, retries: int = 4) -> bytes:
    """Fetch a URL. ttl=None caches forever; ttl=0 always refetches."""
    path = _cache_path(url)
    if path.exists() and (ttl is None or time.time() - path.stat().st_mtime < ttl):
        return path.read_bytes()
    last_err: Exception | None = None
    for attempt in range(retries):
        _throttle(url)
        try:
            resp = _session().get(url, headers=_headers_for(url), timeout=30)
            if resp.status_code == 200:
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
                tmp.write_bytes(resp.content)
                tmp.replace(path)
                return resp.content
            snippet = " ".join(resp.text[:200].split())
            if resp.status_code in (400, 401, 403, 404):
                # Not transient: retrying a block or a missing file only wastes time (and annoys the server).
                raise FetchError(f"HTTP {resp.status_code} for {url}: {snippet}")
            last_err = FetchError(f"HTTP {resp.status_code} for {url}: {snippet}")
        except requests.RequestException as exc:  # network trouble: retry
            last_err = exc
        if attempt < retries - 1:
            time.sleep(2 ** attempt)
    raise FetchError(str(last_err))


def get_json(url: str, ttl: float | None = 6 * 3600) -> Any:
    return json.loads(get_bytes(url, ttl))


def get_text(url: str, ttl: float | None = 6 * 3600) -> str:
    return get_bytes(url, ttl).decode("utf-8", errors="replace")
