"""Client and parser for NSO monthly international merchandise trade reports."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from calendar import monthrange
from urllib.parse import urljoin, urlparse
import re
import time

import requests

NSO_TRADE_ARCHIVE_URL = "https://nsomalawi.mw/report-type/trade-balance/"
NSO_HOST = "nsomalawi.mw"
MONTH_NAMES = ("January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December")
MONTHS = {name.lower(): number for number, name in enumerate(MONTH_NAMES, 1)}
MONTHS.update({name[:3].lower(): number for name, number in list(MONTHS.items())})
MONTH_YEAR_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[\s,'/-]+(20\d{2}|\d{2})\b",
    re.I,
)
SLUG_DATE_RE = re.compile(
    r"(january|february|march|april|may|june|july|august|september|october|november|december)-(20\d{2})",
    re.I,
)

@dataclass(frozen=True)
class NSOTradeObservation:
    period_start: date
    period_end: date
    exports_usd_millions: Decimal
    imports_usd_millions: Decimal
    trade_balance_usd_millions: Decimal

@dataclass(frozen=True)
class ParsedNSOTrade:
    observations: list[NSOTradeObservation]
    report_period: date

class _DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.table, self.row = [], None, None
        self.cell, self.cell_parts = False, []
        self.links, self.anchor = [], None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()
        if tag == "table" and self.table is None:
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell, self.cell_parts = True, []
        elif tag == "a" and attrs.get("href"):
            self.anchor = {"href": attrs["href"], "parts": []}
        elif tag in {"br", "p", "div"} and self.cell:
            self.cell_parts.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self.cell and self.row is not None:
            self.row.append(" ".join("".join(self.cell_parts).split()))
            self.cell = False
        elif tag == "tr" and self.row is not None and self.table is not None:
            if self.row:
                self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None
        elif tag == "a" and self.anchor is not None:
            self.links.append((self.anchor["href"], " ".join("".join(self.anchor["parts"]).split())))
            self.anchor = None

    def handle_data(self, data):
        if self.cell:
            self.cell_parts.append(data)
        if self.anchor is not None:
            self.anchor["parts"].append(data)

def _parse_month_year(value):
    match = MONTH_YEAR_RE.search(value or "")
    if not match:
        return None
    month_name, year_text = match.groups()
    month = MONTHS.get(month_name.lower())
    year = int(year_text)
    if year < 100:
        year += 2000
    return date(year, month, 1) if month else None

def _report_period(href, title):
    match = SLUG_DATE_RE.search(urlparse(href).path.lower()) or SLUG_DATE_RE.search(title.lower())
    if match:
        return date(int(match.group(2)), MONTHS[match.group(1).lower()], 1)
    return _parse_month_year(title)

def parse_nso_trade_archive(html):
    if not isinstance(html, str) or not html.strip():
        raise ValueError("NSO trade archive response was empty")
    parser = _DocumentParser()
    parser.feed(html)
    reports = {}
    for href, title in parser.links:
        absolute = urljoin(NSO_TRADE_ARCHIVE_URL, href)
        parsed = urlparse(absolute)
        if parsed.scheme != "https" or parsed.hostname != NSO_HOST:
            continue
        if "/statistical-report/" not in parsed.path:
            continue
        if not re.search(r"trade|merchandise", parsed.path, re.I):
            continue
        period = _report_period(absolute, title)
        if period:
            reports[period] = absolute
    if not reports:
        raise ValueError("No dated official NSO trade report links found in archive")
    return sorted(((period, url) for period, url in reports.items()), reverse=True)

def parse_nso_trade_report(html):
    if not isinstance(html, str) or not html.strip():
        raise ValueError("NSO trade report response was empty")
    if not re.search(r"\bprovisional\b", html, re.I):
        raise ValueError("NSO trade report does not identify its figures as provisional")
    parser = _DocumentParser()
    parser.feed(html)
    observations = []
    for table in parser.tables:
        for row in table:
            if len(row) < 4:
                continue
            period = _parse_month_year(row[0])
            if period is None:
                continue
            try:
                values = [Decimal(cell.replace(",", "").replace("$", "").strip()) for cell in row[1:4]]
            except (InvalidOperation, ValueError):
                continue
            exports, imports, balance = values
            if (not all(value.is_finite() for value in values)
                or exports < 0 or imports < 0
                or abs((exports - imports) - balance) > Decimal("0.5")):
                raise ValueError(f"Invalid or unreconciled trade values for {period:%Y-%m}")
            observations.append(NSOTradeObservation(
                period_start=period,
                period_end=date(period.year, period.month, monthrange(period.year, period.month)[1]),
                exports_usd_millions=exports,
                imports_usd_millions=imports,
                trade_balance_usd_millions=balance,
            ))
    if not observations:
        raise ValueError("No monthly exports, imports and trade balance rows found in NSO report")
    observations.sort(key=lambda item: item.period_start)
    if len({item.period_start for item in observations}) != len(observations):
        raise ValueError("Duplicate monthly trade periods in NSO report")
    return ParsedNSOTrade(observations, observations[-1].period_start)

class NSOTradeClient:
    def __init__(self, timeout=30, session=None, max_retries=3, backoff_seconds=1.0):
        if timeout <= 0 or max_retries < 1:
            raise ValueError("timeout and max_retries must be positive")
        self.timeout, self.session = timeout, session or requests.Session()
        self.max_retries, self.backoff_seconds = max_retries, backoff_seconds

    def _get(self, url):
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(url, timeout=self.timeout, headers={
                    "User-Agent": "MEID-data-ingestion/1.0 (+https://github.com/Naive16/Malawi-Economic-Intelligence-Dashboard)",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "en",
                    "Cache-Control": "no-cache",
                })
                response.raise_for_status()
                raw = response.content
                if not raw:
                    raise ValueError("NSO returned an empty response")
                return raw.decode(response.encoding or "utf-8", errors="replace"), raw
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt + 1 == self.max_retries:
                    break
                time.sleep(min(self.backoff_seconds * (2 ** attempt), 20))
        raise RuntimeError(f"Unable to retrieve official NSO trade page: {last_error}") from last_error

    def fetch_latest_report(self):
        archive_html, _ = self._get(NSO_TRADE_ARCHIVE_URL)
        reports = parse_nso_trade_archive(archive_html)
        report_period, report_url = reports[0]
        report_html, raw = self._get(report_url)
        parsed = parse_nso_trade_report(report_html)
        if parsed.report_period != report_period:
            raise ValueError(
                f"NSO archive says {report_period:%Y-%m}, but report data ends at {parsed.report_period:%Y-%m}"
            )
        return report_url, report_html, raw
