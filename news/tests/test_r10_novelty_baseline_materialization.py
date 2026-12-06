from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from ai_market_news.assess_source_novelty import assess_source_novelty, content_fingerprint, identity_key
from ai_market_news.collector_common import CollectorError
from ai_market_news.r10_novelty_baseline import load_baseline_records, main

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "news/config/r10_novelty_baseline.json"


class R10NoveltyBaselineMaterializationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = json.loads(CONFIG.read_text(encoding="utf-8"))

    def _copy_repo(self, mutate=None) -> Path:
        temp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, temp)
        target = temp / self.config["identity_evidence_path"]
        target.parent.mkdir(parents=True)
        raw = (ROOT / self.config["identity_evidence_path"]).read_bytes()
        if mutate is not None:
            raw = mutate(raw)
        target.write_bytes(raw)
        return temp

    def test_committed_evidence_reproduces_frozen_identity_set(self) -> None:
        records = load_baseline_records(self.config, root=ROOT)
        keys = {identity_key(record) for record in records}
        self.assertEqual(len(keys), 62)
        self.assertEqual(len(records), self.config["identity_count"])
        self.assertEqual(content_fingerprint(keys), self.config["identity_set_sha256"])
        self.assertEqual(
            content_fingerprint(keys),
            "eab88e001175fd2bc96173239bbeba4a7d2c6aa6e2d1adb3902cdfc938394f0c",
        )

    def test_evidence_bytes_match_private_registry_pin(self) -> None:
        raw = (ROOT / self.config["identity_evidence_path"]).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.config["identity_evidence_sha256"])
        provenance = self.config["identity_evidence_provenance"]
        self.assertEqual(provenance["registry_identity_evidence_sha256"], self.config["identity_evidence_sha256"])

    def test_tampered_evidence_fails_closed(self) -> None:
        root = self._copy_repo(lambda raw: raw.replace(b'"MU"', b'"MX"', 1))
        with self.assertRaisesRegex(CollectorError, "hash mismatch"):
            load_baseline_records(self.config, root=root)

    def test_wrong_fingerprint_fails_closed(self) -> None:
        config = {**self.config, "identity_set_sha256": "0" * 64}
        with self.assertRaisesRegex(CollectorError, "fingerprint mismatch"):
            load_baseline_records(config, root=ROOT)

    def test_wrong_count_fails_closed(self) -> None:
        config = {**self.config, "identity_count": 61}
        with self.assertRaisesRegex(CollectorError, "count mismatch"):
            load_baseline_records(config, root=ROOT)

    def test_run_identity_mismatch_fails_closed(self) -> None:
        config = {**self.config, "run_id": "1"}
        with self.assertRaisesRegex(CollectorError, "run ID mismatch"):
            load_baseline_records(config, root=ROOT)

    def test_path_escape_is_rejected(self) -> None:
        config = {**self.config, "identity_evidence_path": "../outside.json"}
        with self.assertRaisesRegex(CollectorError, "inside the repository"):
            load_baseline_records(config, root=ROOT)

    def test_cli_output_is_usable_novelty_baseline(self) -> None:
        temp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, temp)
        output = temp / "baseline/records/news.jsonl"
        self.assertEqual(main(["--config", str(CONFIG), "--root", str(ROOT), "--output", str(output)]), 0)
        report = assess_source_novelty(current_path=output, previous_path=output)
        self.assertEqual(report["previous_source_content_sha256"], self.config["identity_set_sha256"])
        self.assertEqual(report["novelty_disposition"], "duplicate_identity_set")
        self.assertEqual(report["unchanged_record_count"], 62)
        first = output.read_bytes()
        main(["--config", str(CONFIG), "--root", str(ROOT), "--output", str(output)])
        self.assertEqual(output.read_bytes(), first, "materialization must be deterministic")


if __name__ == "__main__":
    unittest.main()
