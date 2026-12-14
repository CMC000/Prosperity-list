"""Euro foreign exchange reference rates published daily by the ECB."""
from __future__ import annotations

import xml.etree.ElementTree as ET

from .. import http

ECB_DAILY = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
SOURCE = {"title": "European Central Bank euro reference rates", "url":
          "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html"}


def parse_ecb(xml_bytes: bytes) -> tuple[str, dict[str, float]]:
    root = ET.fromstring(xml_bytes)
    rates = {"EUR": 1.0}
    date = ""
    for el in root.iter():
        if el.get("time"):
            date = el.get("time")
        if el.get("currency") and el.get("rate"):
            rates[el.get("currency")] = float(el.get("rate"))
    return date, rates


class FX:
    def __init__(self, rates: dict[str, float] | None = None, date: str = ""):
        if rates is None:
            date, rates = parse_ecb(http.get_bytes(ECB_DAILY, ttl=3600))
        self.rates = rates
        self.date = date

    def to_usd(self, amount: float, currency: str) -> float:
        if currency == "USD":
            return amount
        # ECB quotes units of currency per 1 EUR.
        return amount / self.rates[currency] * self.rates["USD"]

    def usd_per(self, currency: str) -> float:
        return self.to_usd(1.0, currency)
