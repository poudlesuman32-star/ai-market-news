from __future__ import annotations

import unittest

from ai_market_news.collector_common import CollectorError
from ai_market_news.live_http import HttpResult
from ai_market_news.sec_adapter_compat import (
    EXHIBIT_DOCUMENT_MAX_BYTES,
    FILING_INDEX_MAX_BYTES,
    PERIODIC_REPORT_PRIMARY_DOCUMENT_MAX_BYTES,
    PRIMARY_DOCUMENT_MAX_BYTES,
    collect_sec_live,
    periodic_report_primary_urls,
)
from ai_market_news.verify_live_source_coverage import EXPECTED_DOCUMENT_LIMITS

CONFIG = {
    "schema_version": "1.0.0",
    "forms": ["8-K", "10-K", "10-Q"],
    "companies": [{"ticker": "MU", "cik": "0000723125", "company_name": "Micron Technology, Inc."}],
}
ROOT = "https://www.sec.gov/Archives/edgar/data/723125"
TENK_URL = f"{ROOT}/000072312526000030/mu-20260828.htm"
EIGHTK_URL = f"{ROOT}/000072312526000031/mu-20261001.htm"
PAYLOAD = {
    "cik": "723125",
    "filings": {"recent": {
        "accessionNumber": ["0000723125-26-000030", "0000723125-26-000031"],
        "form": ["10-K", "8-K"],
        "acceptanceDateTime": ["2026-10-09T16:21:00Z", "2026-10-01T00:02:22Z"],
        "filingDate": ["2026-10-09", "2026-10-01"],
        "reportDate": ["2026-08-28", "2026-09-30"],
        "primaryDocument": ["mu-20260828.htm", "mu-20261001.htm"],
        "primaryDocDescription": ["Annual report", "Current report"],
        "items": ["", "2.02,9.01"],
    }},
}


def _bounded(body_size: int):
    """Fake fetcher that enforces max_bytes exactly like live_http.fetch_bytes."""
    observed: dict[str, int] = {}

    def document_fetcher(url: str, **kwargs: object) -> HttpResult:
        limit = int(kwargs["max_bytes"])
        observed[url] = limit
        if url.endswith("-index.html"):
            body = b"<table><tr><td>no exhibits</td></tr></table>"
        else:
            body = b"<html><body>" + b"a" * body_size + b"</body></html>"
        if len(body) > limit:
            raise CollectorError(f"response exceeds {limit} bytes")
        return HttpResult(body=body, final_url=url, request_count=1, content_type="text/html")

    return document_fetcher, observed


def _collect(body_size: int):
    document_fetcher, observed = _bounded(body_size)
    records, metrics = collect_sec_live(
        CONFIG,
        collected_at_utc="2026-10-14T18:00:00Z",
        user_agent="PPI Test contact@example.com",
        lookback_days=30,
        fetcher=lambda url, **kwargs: (PAYLOAD, 1),
        document_fetcher=document_fetcher,
    )
    return records, metrics, observed


class SecPeriodicReportLimitTests(unittest.TestCase):
    def test_limits_are_frozen_values(self) -> None:
        self.assertEqual(PRIMARY_DOCUMENT_MAX_BYTES, 2_000_000)
        self.assertEqual(PERIODIC_REPORT_PRIMARY_DOCUMENT_MAX_BYTES, 15_000_000)
        self.assertEqual(
            EXPECTED_DOCUMENT_LIMITS,
            {
                "primary_document": PRIMARY_DOCUMENT_MAX_BYTES,
                "periodic_report_primary_document": PERIODIC_REPORT_PRIMARY_DOCUMENT_MAX_BYTES,
                "filing_index": FILING_INDEX_MAX_BYTES,
                "exhibit_document": EXHIBIT_DOCUMENT_MAX_BYTES,
            },
        )

    def test_only_periodic_report_primary_urls_are_selected(self) -> None:
        payload = {
            "filings": {"recent": {
                "accessionNumber": ["0000723125-26-000030", "0000723125-26-000031", "0000723125-26-000032", "x-1"],
                "form": ["10-K", "8-K", "20-F", "10-Q"],
                "primaryDocument": ["mu-20260828.htm", "mu-20261001.htm", "f20.htm", "q.htm"],
            }},
        }
        self.assertEqual(
            periodic_report_primary_urls(payload, cik="0000723125"),
            {TENK_URL, f"{ROOT}/000072312526000032/f20.htm"},
        )
        self.assertEqual(periodic_report_primary_urls({"filings": {}}, cik="0000723125"), set())
        self.assertEqual(periodic_report_primary_urls(payload, cik="not-a-cik"), set())

    def test_three_megabyte_ten_k_is_enriched_but_eight_k_keeps_two_megabyte_limit(self) -> None:
        records, metrics, observed = _collect(3_000_000)
        self.assertEqual(observed[TENK_URL], PERIODIC_REPORT_PRIMARY_DOCUMENT_MAX_BYTES)
        self.assertEqual(observed[EIGHTK_URL], PRIMARY_DOCUMENT_MAX_BYTES)
        tenk = next(record for record in records if record["filing_type"] == "10-K")
        self.assertIn("Verified primary-document excerpt", tenk["summary"])
        self.assertIn("0000723125-26-000030", metrics["primary_document_sha256"])
        self.assertEqual(
            metrics["enrichment_failures"],
            ["sec_edgar:MU:0000723125-26-000031:primary_document:response_too_large"],
        )

    def test_periodic_report_above_cap_still_fails_closed(self) -> None:
        _, metrics, _ = _collect(16_000_000)
        self.assertIn(
            "sec_edgar:MU:0000723125-26-000030:primary_document:response_too_large",
            metrics["enrichment_failures"],
        )


if __name__ == "__main__":
    unittest.main()
