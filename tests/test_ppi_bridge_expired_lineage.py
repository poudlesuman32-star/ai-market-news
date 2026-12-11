from pathlib import Path
import re
import unittest

BRIDGES = {
    ".github/workflows/ppi-public-first-chain-depth-bridge.yml": (
        ".github/workflows/ppi-openfigi-mapping-artifact-review.yml",
        "REVIEW_ID",
        "Exact non-expired OpenFIGI review artifact was not uniquely resolved.",
    ),
    ".github/workflows/ppi-immutable-snapshot-review-bridge.yml": (
        ".github/workflows/ppi-immutable-universe-snapshot-pilot.yml",
        "SNAPSHOT_ID",
        "Exact non-expired immutable snapshot artifact was not uniquely resolved.",
    ),
}


class BridgeExpiredLineageTests(unittest.TestCase):
    def test_lineage_past_producer_retention_stops_without_passing_gate(self) -> None:
        for bridge_path, (producer_path, id_var, missing_message) in BRIDGES.items():
            with self.subTest(bridge=bridge_path):
                bridge = Path(bridge_path).read_text(encoding="utf-8")
                producer = Path(producer_path).read_text(encoding="utf-8")
                self.assertEqual(re.findall(r"retention-days: (\d+)", producer), ["14"])
                block = bridge.split('if [[ ! "$artifact_id" =~ ^[0-9]+$ ]]; then', 1)[1].split("\n          fi\n", 1)[0]
                self.assertIn(f'"repos/${{GITHUB_REPOSITORY}}/actions/runs/${{{id_var}}}" --jq \'.created_at\'', block)
                self.assertNotIn("--jq '.updated_at'", block)
                self.assertIn("if (( age_seconds > 14 * 24 * 3600 )); then", block)
                stale, recent = block.split("            fi\n", 1)
                self.assertIn("exit 0", stale)
                self.assertNotIn("gate_passed", stale)
                # A recent run whose exact artifact is missing still fails closed.
                self.assertIn(missing_message, recent)
                self.assertIn("exit 1", recent)

    def test_only_the_gate_step_can_pass_the_gate(self) -> None:
        for bridge_path in BRIDGES:
            with self.subTest(bridge=bridge_path):
                bridge = Path(bridge_path).read_text(encoding="utf-8")
                gate = bridge.split("id: gate\n", 1)[1].split("\n      - name: ", 1)[0]
                stale_exit = gate.index("no current lineage to bridge")
                self.assertGreater(gate.index("printf 'gate_passed=true\\n'"), stale_exit)


if __name__ == "__main__":
    unittest.main()
