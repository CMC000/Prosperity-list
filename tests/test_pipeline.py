from pathlib import Path

import pytest

from pipeline import compute, holdings, registry, validate
from pipeline.providers import sec
from pipeline.providers.fx import FX, parse_ecb
from pipeline.providers.prices import Quote

FIX = Path(__file__).parent / "fixtures"
SRC = {"title": "test source", "url": "https://example.org/x"}


def filing(acc="0000000001-26-000001", filed="2026-11-13", form="4"):
    return sec.Filing(cik="99", form=form, accession=acc, filing_date=filed,
                      report_date="", primary_document="x.xml")


ENTRY = {
    "slug": "example", "company": "Example", "status": "public", "country": "US", "founded": 2000,
    "cik": "1", "founder_source": SRC,
    "founders": [{"name": "Jane Doe", "owner_ciks": ["99"]}],
    "classes": [
        {"key": "a", "label": "Class A", "ticker": "EXA", "xbrl_member": "us-gaap:CommonClassAMember",
         "form4_titles": ["class a common"]},
        {"key": "b", "label": "Class B", "priced_as": "a", "conversion_ratio": 1,
         "xbrl_member": "us-gaap:CommonClassBMember", "form4_titles": ["class b common"]},
    ],
}


def fake_services(price=10.0, docs=None):
    report = sec.SharesReport(filing=filing(form="10-Q"),
                              counts=sec.parse_cover_shares((FIX / "cover_sample.xml").read_bytes()))
    doc = sec.parse_ownership_xml((FIX / "form4_sample.xml").read_bytes(), filing())
    return compute.Services(
        fx=FX({"EUR": 1.0, "USD": 1.10, "CAD": 1.50}, "2026-12-11"),
        quote=lambda sym, d: Quote(sym, price, "2026-12-11", "USD", SRC),
        shares_report=lambda cik: report,
        ownership_docs=lambda owner, issuer: docs if docs is not None else [doc],
    )


def test_cover_page_shares_by_class():
    counts = sec.parse_cover_shares((FIX / "cover_sample.xml").read_bytes())
    assert {(c.member, c.shares) for c in counts} == {
        ("us-gaap:CommonClassAMember", 90000), ("us-gaap:CommonClassBMember", 10000)}
    assert counts[0].as_of == "2026-10-20"


def test_form4_parsing_skips_derivatives_and_resolves_footnotes():
    doc = sec.parse_ownership_xml((FIX / "form4_sample.xml").read_bytes(), filing())
    assert doc.issuer_cik == "0000000001"
    assert len(doc.rows) == 4
    trusts = [r.nature for r in doc.rows if not r.direct]
    assert "Jane Doe 2012 Trust" in trusts[0] and "Doe Holdings" in trusts[1]


def test_holdings_take_latest_row_and_sum_distinct_entities():
    positions, warnings = holdings.resolve(ENTRY, fake_services().ownership_docs)
    by_class = {p.share_class: p.shares for p in positions}
    assert by_class == {"a": 900, "b": 7500}
    assert not warnings


def test_newer_filing_replaces_older_value():
    old = sec.parse_ownership_xml((FIX / "form4_sample.xml").read_bytes(), filing())
    newer = sec.parse_ownership_xml(
        (FIX / "form4_sample.xml").read_bytes().replace(b"<value>900</value>", b"<value>400</value>")
        .replace(b"2026-11-12", b"2026-12-01"), filing(acc="0000000001-26-000002", filed="2026-12-02"))
    positions, _ = holdings.resolve(ENTRY, lambda o, i: [old, newer])
    assert {p.share_class: p.shares for p in positions}["a"] == 400


def test_joint_filing_not_double_counted():
    entry = {**ENTRY, "founders": [{"name": "Jane Doe", "owner_ciks": ["99"]},
                                   {"name": "John Doe", "owner_ciks": ["98"]}]}
    doc = sec.parse_ownership_xml((FIX / "form4_sample.xml").read_bytes(), filing())
    positions, _ = holdings.resolve(entry, lambda o, i: [doc])
    assert sum(p.shares for p in positions) == 900 + 7500


def test_baseline_used_when_newer_than_filings():
    entry = {**ENTRY, "holdings_baseline": [
        {"founder": "Jane Doe", "class": "a", "shares": 123, "as_of": "2027-01-01", "source": SRC}]}
    positions, _ = holdings.resolve(entry, fake_services().ownership_docs)
    a = next(p for p in positions if p.share_class == "a")
    assert (a.shares, a.method) == (123, "baseline")


def test_multi_class_public_computation():
    row = compute.compute_entry(ENTRY, "2026-12-11", fake_services(price=10.0))
    assert row["equity_value_usd"] == pytest.approx(100000 * 10)
    assert row["founders_value_usd"] == pytest.approx((900 + 7500) * 10)
    assert row["others_value_usd"] == pytest.approx((100000 - 8400) * 10)
    assert row["others_pct"] == pytest.approx(0.916)


def test_adr_listing_ratio_and_fx():
    entry = {**ENTRY, "classes": [{**ENTRY["classes"][0], "listing_ratio": 5}, ENTRY["classes"][1]]}
    svc = fake_services()
    svc.quote = lambda sym, d: Quote(sym, 150.0, "2026-12-11", "CAD", SRC)
    row = compute.compute_entry(entry, "2026-12-11", svc)
    per_share_usd = 150 / 1.5 * 1.1 / 5
    assert row["equity_value_usd"] == pytest.approx(100000 * per_share_usd)


def test_private_uses_latest_valuation_before_date():
    entry = {"slug": "priv", "company": "Priv", "status": "private", "country": "US", "founded": 2010,
             "founder_source": SRC, "founders": [{"name": "A"}, {"name": "B"}],
             "valuations": [
                 {"date": "2025-01-01", "value": 100e9, "currency": "USD", "kind": "priced_round", "source": SRC, "confidence": "A"},
                 {"date": "2026-06-01", "value": 200e9, "currency": "EUR", "kind": "tender_offer", "source": SRC, "confidence": "B"},
                 {"date": "2027-06-01", "value": 999e9, "currency": "USD", "kind": "priced_round", "source": SRC, "confidence": "A"}],
             "founder_stakes": [
                 {"founder": "A", "fraction": 0.2, "as_of": "2026-01-01", "source": SRC, "confidence": "B"},
                 {"founder": "B", "fraction": 0.1, "as_of": "2026-01-01", "source": SRC, "confidence": "C"}]}
    row = compute.compute_entry(entry, "2026-12-11", fake_services())
    assert row["equity_value_usd"] == pytest.approx(220e9)
    assert row["others_value_usd"] == pytest.approx(220e9 * 0.7)
    assert row["confidence"] == "C"


def test_validation_flags_big_moves_and_bad_stakes():
    row = compute.compute_entry(ENTRY, "2026-12-11", fake_services())
    validate.check_row(row, "2026-12-11", {"equity_value_usd": row["equity_value_usd"] / 2})
    assert any("moved" in f["text"] for f in row["flags"])
    bad = {**row, "flags": [], "founders_value_usd": row["equity_value_usd"] * 2}
    validate.check_row(bad, "2026-12-11", None)
    assert validate.has_error(bad)


def test_missing_shares_is_an_error_and_unranked():
    svc = fake_services()
    svc.shares_report = lambda cik: None
    row = compute.compute_entry(ENTRY, "2026-12-11", svc)
    assert validate.has_error(row)
    assert compute.rank([row]) == []


def test_ecb_parse():
    xml = b"""<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01"
      xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref"><Cube><Cube time="2026-12-11">
      <Cube currency="USD" rate="1.0754"/><Cube currency="JPY" rate="160.1"/></Cube></Cube></gesmes:Envelope>"""
    date, rates = parse_ecb(xml)
    assert date == "2026-12-11" and rates["USD"] == 1.0754
    assert FX(rates).to_usd(160.1, "JPY") == pytest.approx(1.0754)


def test_registry_is_valid():
    entries = registry.load()
    assert entries, "registry should not be empty"


def test_charitable_holdings_count_as_given_away():
    raw = (FIX / "form4_sample.xml").read_bytes().replace(b"Doe Holdings LLC", b"Doe Family Foundation")
    doc = sec.parse_ownership_xml(raw, filing())
    positions, _ = holdings.resolve(ENTRY, lambda o, i: [doc])
    b = next(p for p in positions if p.share_class == "b")
    assert b.shares == 5000
    assert any(d["excluded"] == "charitable entity" for d in b.detail)


def test_relabelled_old_holding_not_double_counted():
    new = sec.parse_ownership_xml((FIX / "form4_sample.xml").read_bytes(), filing())
    old = sec.parse_ownership_xml(
        (FIX / "form4_sample.xml").read_bytes().replace(b"Jane Doe 2012 Trust", b"Doe Revocable Trust")
        .replace(b"2026-11-12", b"2024-01-05"), filing(acc="0000000001-24-000009", filed="2024-01-08"))
    positions, warnings = holdings.resolve(ENTRY, lambda o, i: [old, new])
    b = next(p for p in positions if p.share_class == "b")
    assert b.shares == 7500          # the 2024 label is not added on top
    assert any(d["excluded"] and "re-reported" in d["excluded"] for d in b.detail)


def test_baseline_kept_when_newer_forms4_disagree():
    entry = {**ENTRY, "holdings_baseline": [
        {"founder": "Jane Doe", "class": "b", "shares": 50000, "as_of": "2026-04-01", "source": SRC}]}
    positions, warnings = holdings.resolve(entry, fake_services().ownership_docs)
    b = next(p for p in positions if p.share_class == "b")
    assert (b.shares, b.method) == (50000, "baseline")   # later filings only restate holdings


def test_founder_shares_capped_at_outstanding():
    entry = {**ENTRY, "holdings_baseline": [
        {"founder": "Jane Doe", "class": "b", "shares": 20000, "as_of": "2027-01-01", "source": SRC}]}
    row = compute.compute_entry(entry, "2026-12-11", fake_services())
    assert row["founders_value_usd"] == pytest.approx((900 + 10000) * 10)
    assert any("exceeds shares outstanding" in f["text"] for f in row["flags"])


def test_baseline_rolled_forward_with_later_transactions():
    raw = (FIX / "form4_sample.xml").read_bytes().replace(
        b"<transactionDate><value>2026-11-12</value></transactionDate>",
        b"<transactionDate><value>2026-11-12</value></transactionDate>"
        b"<transactionCoding><transactionCode>S</transactionCode></transactionCoding>"
        b"<transactionAmounts><transactionShares><value>100</value></transactionShares>"
        b"<transactionAcquiredDisposedCode><value>D</value></transactionAcquiredDisposedCode></transactionAmounts>", 1)
    doc = sec.parse_ownership_xml(raw, filing())
    entry = {**ENTRY, "holdings_baseline": [
        {"founder": "Jane Doe", "class": "a", "shares": 5000, "as_of": "2026-04-01", "source": SRC}]}
    positions, _ = holdings.resolve(entry, lambda o, i: [doc])
    a = next(p for p in positions if p.share_class == "a")
    assert (a.shares, a.method) == (4900, "baseline+form4")
    assert a.detail[0]["holding"].startswith("Baseline")


def test_one_failed_price_lookup_is_flagged_for_that_class_only():
    def quote(sym, d):
        if sym == "EXA":
            raise LookupError("boom")
        return Quote(sym, 10.0, "2026-12-11", "USD", SRC)
    entry = {**ENTRY, "classes": [
        {"key": "a", "label": "Class A", "ticker": "EXA", "xbrl_member": "us-gaap:CommonClassAMember", "form4_titles": ["class a common"]},
        {"key": "b", "label": "Class B", "ticker": "EXB", "xbrl_member": "us-gaap:CommonClassBMember", "form4_titles": ["class b common"]}]}
    svc = fake_services()
    svc.quote = quote
    row = compute.compute_entry(entry, "2026-12-11", svc)
    errors = [f["text"] for f in row["flags"] if f["level"] == "error"]
    assert len(errors) == 1 and "Class A (EXA)" in errors[0] and "boom" in errors[0]
    assert row["equity_value_usd"] > 0          # Class B still priced, not zeroed by the failure
    assert validate.has_error(row)               # but the entry is not published as-is


def test_yahoo_bad_responses_give_clear_errors(monkeypatch):
    from pipeline import http
    from pipeline.providers import prices
    forgotten = []
    monkeypatch.setattr(http, "forget", forgotten.append)
    monkeypatch.setattr(http, "get_json", lambda url, ttl=None: {"chart": {"result": None, "error": {"code": "Too Many Requests"}}})
    with pytest.raises(LookupError, match="no usable chart data for AAA.*Too Many Requests.*rate-limited"):
        prices.yahoo_close("AAA", "2026-12-11")
    assert forgotten                              # the bad body is not left in the cache

    def not_json(url, ttl=None):
        raise ValueError("Expecting value")
    monkeypatch.setattr(http, "get_json", not_json)
    with pytest.raises(LookupError, match="non-JSON response for BBB"):
        prices.yahoo_close("BBB", "2026-12-11")


def test_403_is_not_retried_and_keeps_the_response_text(monkeypatch, tmp_path):
    from pipeline import config, http
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(config, "SEC_USER_AGENT", "Prosperity List test@example.org")
    calls = []

    class Resp:
        status_code, content, text = 403, b"", "Your Request Originates from an Undeclared Automated Tool"

    monkeypatch.setattr(http, "_session", lambda: type("S", (), {"get": lambda self, *a, **k: (calls.append(1), Resp())[1]})())
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    with pytest.raises(http.FetchError, match="HTTP 403.*Undeclared Automated Tool"):
        http.get_bytes("https://data.sec.gov/x.json", ttl=0)
    assert len(calls) == 1


def test_sec_user_agent_without_email_is_rejected_clearly(monkeypatch):
    from pipeline import config, http
    monkeypatch.setattr(config, "SEC_USER_AGENT", "Prosperity List")
    with pytest.raises(http.FetchError, match="must include a contact email"):
        http._headers_for("https://data.sec.gov/x.json")


def test_unreadable_periodic_report_gives_one_error_with_the_cause():
    svc = fake_services()

    def boom(cik):
        raise RuntimeError("HTTP 403 for https://data.sec.gov/...: Undeclared Automated Tool")
    svc.shares_report = boom
    row = compute.compute_entry(ENTRY, "2026-12-11", svc)
    errors = [f["text"] for f in row["flags"] if f["level"] == "error"]
    assert len(errors) == 1 and "Undeclared Automated Tool" in errors[0]


def test_preflight_reports_sec_and_price_problems(monkeypatch):
    from pipeline import build, http
    from pipeline.providers import prices

    def fail(*a, **k):
        raise http.FetchError("HTTP 403 for https://data.sec.gov/x: blocked")
    monkeypatch.setattr(http, "get_bytes", fail)
    monkeypatch.setattr(prices, "close", lambda *a: (_ for _ in ()).throw(LookupError("no quote")))
    problems = build.preflight("2026-12-11")
    assert len(problems) == 2 and "blocked" in problems[0] and "no quote" in problems[1]


def test_last_completed_session():
    import datetime as dt
    from pipeline.build import last_completed_session as lcs
    ny = lambda y, m, d, h, mi=0: dt.datetime(y, m, d, h, mi)
    assert lcs(ny(2026, 12, 16, 9)) == dt.date(2026, 12, 15)      # Wed morning: Tuesday's close
    assert lcs(ny(2026, 12, 16, 16, 10)) == dt.date(2026, 12, 15)  # closing auction still settling
    assert lcs(ny(2026, 12, 16, 20)) == dt.date(2026, 12, 16)     # Wed evening: today's close
    assert lcs(ny(2026, 12, 19, 12)) == dt.date(2026, 12, 18)     # Saturday: Friday
    assert lcs(ny(2026, 12, 28, 9)) == dt.date(2026, 12, 24)      # after Christmas Day (Fri 25th) and a weekend
    assert lcs(ny(2026, 12, 25, 20)) == dt.date(2026, 12, 24)     # holiday evening: nothing new


def _yahoo_payload(last_close, market_time, session_end=1000):
    day = 86400
    return {"chart": {"result": [{"meta": {
        "gmtoffset": 0, "currency": "USD", "regularMarketPrice": 264.38, "regularMarketTime": market_time,
        "currentTradingPeriod": {"regular": {"end": session_end}}},
        "timestamp": [0, day], "indicators": {"quote": [{"close": [250.0, last_close]}]}}]}}


def test_official_close_used_when_the_bar_has_none_yet_but_only_after_the_session(monkeypatch):
    from pipeline import http
    from pipeline.providers import prices
    # finished session: last trade at/after the regular-session end, on the last bar's day
    monkeypatch.setattr(http, "get_json", lambda url, ttl=None: _yahoo_payload(None, 86400 + 500, session_end=86400 + 500))
    q = prices.yahoo_close("AMZN", "1970-01-03")
    assert (q.close, q.date) == (264.38, "1970-01-02")
    # session still open: no close yet, so fall back to the previous completed bar
    monkeypatch.setattr(http, "get_json", lambda url, ttl=None: _yahoo_payload(None, 86400 + 100, session_end=86400 + 500))
    q = prices.yahoo_close("AMZN", "1970-01-03")
    assert (q.close, q.date) == (250.0, "1970-01-01")


def test_stale_price_is_flagged_and_warned():
    row = compute.compute_entry(ENTRY, "2026-12-11", fake_services())
    for c in row["classes"]:
        c["price_date"] = "2026-12-10"
    row["flags"] = []
    validate.check_row(row, "2026-12-11", None)
    assert any("behind the 2026-12-11 session" in f["text"] for f in row["flags"]) and not validate.has_error(row)
    for c in row["classes"]:
        c["price_date"] = "2026-12-01"
    row["flags"] = []
    validate.check_row(row, "2026-12-11", None)
    assert validate.has_error(row)
