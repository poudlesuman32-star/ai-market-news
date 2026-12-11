#!/usr/bin/env python3
"""Decide whether the latest live news preview slot was missed.

The live preview (`collect-public-news-live.yml`) is scheduled at 01:15,
07:15, 13:15 and 19:15 UTC on weekdays, but GitHub often delays or drops
scheduled runs. The backup workflow calls this resolver and dispatches the
preview only when no trusted, healthy run exists since the latest slot.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SLOT_HOURS = (1, 7, 13, 19)
SLOT_MINUTE = 15
TRUSTED_DISPATCH_ACTOR = "github-actions[bot]"


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def latest_slot(now: datetime) -> datetime:
    for offset in range(9):
        day = (now - timedelta(days=offset)).date()
        if day.weekday() >= 5:
            continue
        for hour in reversed(SLOT_HOURS):
            candidate = datetime(day.year, day.month, day.day, hour, SLOT_MINUTE, tzinfo=timezone.utc)
            if candidate <= now:
                return candidate
    raise ValueError("no weekday preview slot found in the last nine days")


def covering_runs(runs: list[dict[str, Any]], *, slot: datetime, now: datetime) -> list[dict[str, Any]]:
    active = []
    for run in runs:
        created = parse(run["created_at"])
        actor = (run.get("actor") or {}).get("login", "")
        trusted = run.get("event") == "schedule" or (
            run.get("event") == "workflow_dispatch" and actor == TRUSTED_DISPATCH_ACTOR
        )
        healthy = run.get("status") in {"queued", "in_progress", "waiting", "requested", "pending"} or (
            run.get("status") == "completed" and run.get("conclusion") == "success"
        )
        if trusted and healthy and run.get("head_branch") == "main" and slot <= created <= now:
            active.append(run)
    return active


def resolve(current_run: dict[str, Any], runs: list[dict[str, Any]], *, as_of: datetime | None = None) -> dict[str, str]:
    """The backup's creation time picks the slot; coverage counts through ``as_of``.

    A backup can wait for a runner or its concurrency group, so a preview that
    started after the backup was created but before the target runs were
    queried (including one dispatched by an earlier backup) still covers it.
    """
    created = parse(current_run["created_at"])
    slot = latest_slot(created)
    now = max(created, as_of or datetime.now(timezone.utc))
    active = covering_runs(runs, slot=slot, now=now)
    return {
        "dispatch_required": "false" if active else "true",
        "canonical_slot": slot.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "coverage_run_id": str(max(active, key=lambda item: item["created_at"])["id"]) if active else "none",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current-run", type=Path, required=True)
    parser.add_argument("--target-runs", type=Path, required=True)
    args = parser.parse_args()
    current = json.loads(args.current_run.read_text(encoding="utf-8"))
    runs = json.loads(args.target_runs.read_text(encoding="utf-8"))["workflow_runs"]
    for key, value in resolve(current, runs, as_of=datetime.now(timezone.utc)).items():
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
