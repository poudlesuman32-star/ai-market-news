#!/usr/bin/env python3
"""Decide whether the latest live news slot was missed.

The live preview (`collect-public-news-live.yml`) is scheduled at 01:15,
07:15, 13:15 and 19:15 UTC on weekdays, but GitHub often delays or drops
scheduled runs. Only a *scheduled* preview chains to R9 publication through
`workflow_run`: a preview dispatched with GITHUB_TOKEN does not emit that
event. So the backup dispatches the explicit read-only candidate
(`collect-public-news-live-auto.yml`), which hands its exact run to R9
publication with `workflow_dispatch`.

A slot is covered by a healthy scheduled preview, or by any candidate the
backup already dispatched for it (a candidate that fails its novelty gate is
still an attempt, so the slot is not retried).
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
ACTIVE_STATES = {"queued", "in_progress", "waiting", "requested", "pending"}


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


def _in_window(run: dict[str, Any], slot: datetime, now: datetime) -> bool:
    return run.get("head_branch") == "main" and slot <= parse(run["created_at"]) <= now


def scheduled_previews(runs: list[dict[str, Any]], *, slot: datetime, now: datetime) -> list[dict[str, Any]]:
    """Scheduled previews that are running or succeeded; they publish via workflow_run."""
    return [
        run for run in runs
        if run.get("event") == "schedule" and _in_window(run, slot, now) and (
            run.get("status") in ACTIVE_STATES
            or (run.get("status") == "completed" and run.get("conclusion") == "success")
        )
    ]


def backup_candidates(runs: list[dict[str, Any]], *, slot: datetime, now: datetime) -> list[dict[str, Any]]:
    """Candidates a backup already dispatched for this slot, unless cancelled."""
    return [
        run for run in runs
        if run.get("event") == "workflow_dispatch"
        and (run.get("actor") or {}).get("login", "") == TRUSTED_DISPATCH_ACTOR
        and _in_window(run, slot, now)
        and not (run.get("status") == "completed" and run.get("conclusion") == "cancelled")
    ]


def resolve(current_run: dict[str, Any], preview_runs: list[dict[str, Any]],
            candidate_runs: list[dict[str, Any]], *, as_of: datetime | None = None) -> dict[str, str]:
    """The backup's creation time picks the slot; coverage counts through ``as_of``.

    A backup can wait for a runner or its concurrency group, so a run that
    started after the backup was created but before the target runs were
    queried (including one dispatched by an earlier backup) still covers it.
    """
    created = parse(current_run["created_at"])
    slot = latest_slot(created)
    now = max(created, as_of or datetime.now(timezone.utc))
    covering = scheduled_previews(preview_runs, slot=slot, now=now) + backup_candidates(candidate_runs, slot=slot, now=now)
    return {
        "dispatch_required": "false" if covering else "true",
        "canonical_slot": slot.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "coverage_run_id": str(max(covering, key=lambda item: item["created_at"])["id"]) if covering else "none",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current-run", type=Path, required=True)
    parser.add_argument("--preview-runs", type=Path, required=True)
    parser.add_argument("--candidate-runs", type=Path, required=True)
    args = parser.parse_args()

    def load(path: Path) -> list[dict[str, Any]]:
        return json.loads(path.read_text(encoding="utf-8"))["workflow_runs"]

    current = json.loads(args.current_run.read_text(encoding="utf-8"))
    result = resolve(current, load(args.preview_runs), load(args.candidate_runs), as_of=datetime.now(timezone.utc))
    for key, value in result.items():
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
