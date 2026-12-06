from __future__ import annotations

import unittest

from ai_market_news.collector_common import CollectorError, classify_collection_error


class CollectionFailureDetailTests(unittest.TestCase):
    def test_reasons_are_bounded_tokens(self) -> None:
        cases = {
            CollectorError("HTTP 403 while fetching allowlisted primary source"): "http_403",
            CollectorError("response exceeds 4000000 bytes"): "response_too_large",
            CollectorError("network timeout or transport error while fetching allowlisted primary source"): "transport_error",
            CollectorError("primary-source request exhausted retries"): "transport_error",
            CollectorError("official release link left the allowlisted host"): "link_left_allowlist",
            CollectorError("duplicate official release ID: MU:x"): "duplicate_identifier",
            KeyError("title"): "processing_error_keyerror",
        }
        for error, expected in cases.items():
            with self.subTest(error=error):
                self.assertEqual(classify_collection_error(error), expected)

    def test_reason_never_echoes_raw_message(self) -> None:
        reason = classify_collection_error(ValueError("secret-token-abc https://x.invalid/?q=1"))
        self.assertNotIn("secret", reason)
        self.assertNotIn("http", reason)
        self.assertRegex(reason, r"^[a-z0-9_]+$")


if __name__ == "__main__":
    unittest.main()
