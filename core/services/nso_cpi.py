"""Client and parser for the National Statistical Office of Malawi CPI releases."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from calendar import monthrange
from urllib.parse import urljoin, urlparse
import re
import time

import requests

NSO_ARCHIVE_URL = "https://nsomalawi.mw/report-type/consumer-price-index/"
NSO_HOST = "nsomalawi.mw"
MONTHS = {
    name.lower(): number for number, name in enumerate(
        ("January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"), 1
    )
}
MONTHS.update({name[:3].lower(): number for name, number in list(MONTHS.items())})
RETRYABLE = {429, 500, 502, 503, 504}
MONTH_YEAR_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[\s,'/-]+(20\d{2}|\d{2})\b",
    re.I,
)
SLUG_DATE_RE = re.compile(
    r"(january|february|march|april|may|june|july|august|september|october|november|december)-(20\d{2})",
    re.I,
)

@dataclass(frozen=True)
class NSOCPIObservation:
    period_start: date
    period_end: date
    headline_yoy: Decimal
    food_yoy: Decimal
    nonfood_yoy: Decimal

@dataclass(frozen=True)
class ParsedNSOCPI:
    observations: list[NSOCPIObservation]
    report_period: date

class _DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table = None
        self.row = None
        self.cell = None
        self.cell_parts = []
        self.links = []
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()
        if tag == "table":
            if self.table is None:
                self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = True
            self.cell_parts = []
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

def _parse_month_year(value: str) -> date | None:
    match = MONTH_YEAR_RE.search(value or "")
    if not match:
        return None
    month_name, year_text = match.groups()
    month = MONTHS.get(month_name.lower())
    year = int(year_text)
    if year < 100:
        year += 2000
    return date(year, month, 1) if month else None

def _report_period_from_link(href: str, title: str) -> date | None:
    match = SLUG_DATE_RE.search(urlparse(href).path.lower()) or SLUG_DATE_RE.search(title.lower())
    if not match:
        return _parse_month_year(title)
    return date(int(match.group(2)), MONTHS[match.group(1).lower()], 1)

def parse_nso_cpi_archive(html: str) -> list[tuple[date, str]]:
    if not isinstance(html, str) or not html.strip():
        raise ValueError("NSO CPI archive response was empty")
    parser = _DocumentParser()
    parser.feed(html)
    reports = {}
    for href, title in parser.links:
        absolute = urljoin(NSO_ARCHIVE_URL, href)
        parsed_url = urlparse(absolute)
        if parsed_url.scheme != "https" or parsed_url.hostname != NSO_HOST:
            continue
        if "/statistical-report/" not in parsed_url.path:
            continue
        if not re.search(r"consumer-price|cpi", parsed_url.path, re.I):
            continue
        period = _report_period_from_link(absolute, title)
        if period:
            reports[period] = absolute
    if not reports:
        raise ValueError("No dated official NSO CPI report links found in archive")
    return sorted(((period, url) for period, url in reports.items()), reverse=True)

def parse_nso_cpi_report(html: str) -> ParsedNSOCPI:
    if not isinstance(html, str) or not html.strip():
        raise ValueError("NSO CPI report response was empty")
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
                values = [Decimal(cell.replace(",", "").replace("%", "").strip()) for cell in row[1:4]]
            except (InvalidOperation, ValueError):
                continue
            if any(not value.is_finite() or value < 0 or value > 1000 for value in values):
                raise ValueError(f"Invalid CPI inflation value for {period:%Y-%m}")
            observations.append(NSOCPIObservation(
                period_start=period,
                period_end=date(period.year, period.month, monthrange(period.year, period.month)[1]),
                headline_yoy=values[0],
                food_yoy=values[1],
                nonfood_yoy=values[2],
            ))
    if not observations:
        raise ValueError("No monthly headline, food and non-food CPI rows found in NSO report")
    observations.sort(key=lambda item: item.period_start)
    if len({item.period_start for item in observations}) != len(observations):
        raise ValueError("Duplicate monthly CPI periods in NSO report")
    return ParsedNSOCPI(observations=observations, report_period=observations[-1].period_start)

class NSOCPIClient:
    def __init__(self, timeout=30, session=None, max_retries=3, backoff_seconds=1.0):
        if timeout <= 0 or max_retries < 1:
            raise ValueError("timeout and max_retries must be positive")
        self.timeout = timeout
        self.session = session or requests.Session()
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds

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
        raise RuntimeError(f"Unable to retrieve official NSO CPI page: {last_error}") from last_error

    def fetch_latest_report(self):
        archive_html, _ = self._get(NSO_ARCHIVE_URL)
        reports = parse_nso_cpi_archive(archive_html)
        report_period, report_url = reports[0]
        report_html, raw = self._get(report_url)
        parsed = parse_nso_cpi_report(report_html)
        if parsed.report_period != report_period:
            raise ValueError(
                f"NSO archive says {report_period:%Y-%m}, but report data ends at {parsed.report_period:%Y-%m}"
            )
        return report_url, report_html, raw
