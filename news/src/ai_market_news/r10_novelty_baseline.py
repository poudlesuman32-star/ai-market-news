"""Materialize the accepted R10 novelty baseline from repository-retained identity evidence.

The original baseline lived only in a GitHub Actions artifact. Public-repository
artifacts expire after at most 90 days, so the accepted period-4 artifact was
removed and every verification run failed closed. The reviewed canonical
identities are now committed byte-for-byte, pinned by SHA-256, and re-checked
against the frozen identity count and identity-set fingerprint before use.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .assess_source_novelty import IDENTITY_FIELDS, content_fingerprint, identity_key
from .collector_common import CollectorError, require

_SHA256 = re.compile(r"[0-9a-f]{64}")


def _read_json_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CollectorError(f"cannot read valid JSON: {path}") from exc
    require(isinstance(value, dict), f"expected JSON object: {path}")
    return value


def load_baseline_records(config: dict[str, Any], *, root: Path) -> list[dict[str, Any]]:
    """Return identity-only baseline records after fail-closed integrity checks."""

    relative = str(config.get("identity_evidence_path", "")).strip()
    expected_file_sha = str(config.get("identity_evidence_sha256", "")).strip()
    require(bool(relative), "baseline identity evidence path is missing")
    require(_SHA256.fullmatch(expected_file_sha) is not None, "baseline identity evidence hash is invalid")
    evidence_path = (root / relative).resolve()
    require(evidence_path.is_relative_to(root.resolve()), "baseline identity evidence must stay inside the repository")
    try:
        raw = evidence_path.read_bytes()
    except OSError as exc:
        raise CollectorError(f"baseline identity evidence is unreadable: {relative}") from exc
    require(hashlib.sha256(raw).hexdigest() == expected_file_sha, "baseline identity evidence hash mismatch")

    try:
        evidence = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CollectorError("baseline identity evidence is not valid UTF-8 JSON") from exc
    require(isinstance(evidence, dict), "baseline identity evidence must be an object")
    require(evidence.get("sequence") == config.get("sequence"), "baseline identity evidence sequence mismatch")
    require(str(evidence.get("public_workflow_run_id")) == str(config.get("run_id")), "baseline run ID mismatch")
    require(evidence.get("public_workflow_run_attempt") == config.get("run_attempt"), "baseline run attempt mismatch")
    require(evidence.get("source_head_sha") == config.get("head_sha"), "baseline head SHA mismatch")
    require(evidence.get("artifact_name") == config.get("artifact_name"), "baseline artifact name mismatch")
    require(evidence.get("artifact_sha256") == config.get("artifact_sha256"), "baseline artifact digest mismatch")
    require(evidence.get("public_repository") == config.get("repository"), "baseline repository mismatch")
    require(list(evidence.get("identity_fields", [])) == list(IDENTITY_FIELDS), "baseline identity fields changed")

    rows = evidence.get("canonical_identities")
    require(isinstance(rows, list) and rows, "baseline canonical identities are missing")
    records: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        require(isinstance(row, list) and len(row) == len(IDENTITY_FIELDS), f"baseline identity {index} is malformed")
        records.append(dict(zip(IDENTITY_FIELDS, row)))

    keys = {identity_key(record) for record in records}
    require(len(keys) == len(records), "baseline identities contain duplicates")
    require(len(keys) == int(config.get("identity_count", -1)), "baseline identity count mismatch")
    fingerprint = content_fingerprint(keys)
    require(fingerprint == config.get("identity_set_sha256"), "baseline identity-set fingerprint mismatch")
    require(fingerprint == evidence.get("source_content_sha256"), "baseline evidence fingerprint mismatch")
    return sorted(records, key=identity_key)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Materialize the accepted R10 novelty baseline")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    config = _read_json_object(args.config)
    records = load_baseline_records(config, root=args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n" for record in records)
    args.output.write_text(payload, encoding="utf-8")
    print(
        json.dumps(
            {
                "baseline_sequence": config["sequence"],
                "identity_count": len(records),
                "identity_set_sha256": config["identity_set_sha256"],
                "identity_evidence_sha256": config["identity_evidence_sha256"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
