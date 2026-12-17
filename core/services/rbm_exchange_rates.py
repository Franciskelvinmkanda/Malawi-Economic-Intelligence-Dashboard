"""Client and parser for the Reserve Bank of Malawi's official daily rates page."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
import re, time
import requests

RBM_URL = "https://www.rbm.mw/Statistics/MajorRates/Home/"
RETRYABLE = {429, 500, 502, 503, 504}
DATE_RE = re.compile(r"Exchange\s+Rates\s+(\d{1,2}-[A-Za-z]+-\d{4})", re.I)

@dataclass(frozen=True)
class RBMRate:
    currency: str
    buying: Decimal
    middle: Decimal
    selling: Decimal

@dataclass(frozen=True)
class ParsedRBMRates:
    rate_date: date
    rates: list[RBMRate]

class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.headings, self.rows = [], []
        self.heading, self.row, self.cell, self.date_span = False, False, False, False
        self.heading_parts, self.row_parts, self.cell_parts, self.date_parts = [], [], [], []
        self.date_text = ""
    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in {"h1","h2","h3","h4","h5","h6"}:
            self.heading, self.heading_parts = True, []
        elif tag == "tr":
            self.row, self.row_parts = True, []
        elif tag == "span" and dict(attrs).get("id") == "exhangeRateDate":
            self.date_span, self.date_parts = True, []
        elif tag in {"td","th"} and self.row:
            self.cell, self.cell_parts = True, []
    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"h1","h2","h3","h4","h5","h6"} and self.heading:
            value = " ".join("".join(self.heading_parts).split())
            if value: self.headings.append(value)
            self.heading = False
        elif tag == "span" and self.date_span:
            self.date_text = " ".join("".join(self.date_parts).split())
            self.date_span = False
        elif tag in {"td","th"} and self.cell:
            self.row_parts.append(" ".join("".join(self.cell_parts).split()))
            self.cell = False
        elif tag == "tr" and self.row:
            if self.row_parts: self.rows.append(self.row_parts)
            self.row = False
    def handle_data(self, data):
        if self.heading: self.heading_parts.append(data)
        if self.date_span: self.date_parts.append(data)
        if self.cell: self.cell_parts.append(data)

def parse_rbm_exchange_rates(html: str) -> ParsedRBMRates:
    if not isinstance(html, str) or not html.strip():
        raise ValueError("RBM response was empty")
    parser = _PageParser()
    parser.feed(html)
    rate_date = None
    date_candidates = [parser.date_text, *parser.headings]
    for candidate in date_candidates:
        match = DATE_RE.search(candidate) or re.search(r"(\\d{1,2}-[A-Za-z]+-\\d{4})", candidate)
        if match:
            for fmt in ("%d-%B-%Y", "%d-%b-%Y"):
                try:
                    rate_date = datetime.strptime(match.group(1), fmt).date()
                    break
                except ValueError:
                    pass
        if rate_date: break
    if rate_date is None:
        raise ValueError("Could not identify publication date in RBM exchange-rate heading")
    rates = []
    for row in parser.rows:
        if len(row) < 4 or not re.fullmatch(r"[A-Z]{3}", row[0].strip().upper()):
            continue
        try:
            values = [Decimal(x.replace(",", "").strip()) for x in row[1:4]]
        except (InvalidOperation, ValueError):
            continue
        if any(not x.is_finite() or x <= 0 for x in values):
            raise ValueError(f"Invalid positive numeric rate for {row[0]}")
        buying, middle, selling = values
        if not buying <= middle <= selling:
            raise ValueError(f"Buying/middle/selling order invalid for {row[0]}")
        rates.append(RBMRate(row[0].strip().upper(), buying, middle, selling))
    if not rates:
        raise ValueError("No currency rate rows found in RBM table")
    if len({r.currency for r in rates}) != len(rates):
        raise ValueError("Duplicate currencies in RBM table")
    return ParsedRBMRates(rate_date, rates)

class RBMExchangeRatesClient:
    def __init__(self, timeout=30, session=None, max_retries=3, backoff_seconds=1.0):
        if timeout <= 0 or max_retries < 1:
            raise ValueError("timeout and max_retries must be positive")
        self.timeout, self.session = timeout, session or requests.Session()
        self.max_retries, self.backoff_seconds = max_retries, backoff_seconds
    def fetch_latest(self):
        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    RBM_URL, timeout=self.timeout,
                    headers={
                        "User-Agent":"MEID-data-ingestion/1.1 (+https://github.com/Naive16/Malawi-Economic-Intelligence-Dashboard)",
                        "Accept":"text/html,application/xhtml+xml",
                        "Cache-Control":"no-cache",
                    }
                )
                if response.status_code in RETRYABLE: response.raise_for_status()
                response.raise_for_status()
                raw = response.content
                if not raw: raise ValueError("RBM returned an empty response")
                return raw.decode(response.encoding or "utf-8", errors="replace"), raw
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                if attempt + 1 == self.max_retries: break
                time.sleep(min(self.backoff_seconds * (2 ** attempt), 20))
        raise RuntimeError(f"Unable to retrieve official RBM exchange-rate page: {last_error}") from last_error
