import unittest
from pathlib import Path

from scripts.news_preview_slot_backup import latest_slot, parse, resolve

AS_OF = parse("2026-12-11T13:59:00Z")

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / ".github/workflows/news-preview-slot-backup.yml"
PREVIEW = ROOT / ".github/workflows/collect-public-news-live.yml"
PUBLICATION = ROOT / ".github/workflows/ppi-r9-automated-publication.yml"


def run(run_id, created, *, event="schedule", status="completed", conclusion="success",
        actor="github-actions[bot]", branch="main"):
    return {"id": run_id, "created_at": created, "event": event, "status": status,
            "conclusion": conclusion, "actor": {"login": actor}, "head_branch": branch}


class SlotResolverTests(unittest.TestCase):
    def test_latest_slot_on_a_weekday(self) -> None:
        self.assertEqual(latest_slot(parse("2026-12-11T15:00:00Z")).isoformat(), "2026-12-11T13:15:00+00:00")
        self.assertEqual(latest_slot(parse("2026-12-11T01:15:00Z")).isoformat(), "2026-12-11T01:15:00+00:00")
        self.assertEqual(latest_slot(parse("2026-12-11T01:14:59Z")).isoformat(), "2026-12-10T19:15:00+00:00")

    def test_weekend_falls_back_to_friday_evening_slot(self) -> None:
        # 2026-12-13 is a Sunday; 2026-12-14 01:00 is Monday before the first slot.
        self.assertEqual(latest_slot(parse("2026-12-13T12:00:00Z")).isoformat(), "2026-12-11T19:15:00+00:00")
        self.assertEqual(latest_slot(parse("2026-12-14T01:00:00Z")).isoformat(), "2026-12-11T19:15:00+00:00")

    def test_missed_slot_requires_dispatch(self) -> None:
        current = {"created_at": "2026-12-11T13:35:10Z"}
        runs = [run(1, "2026-12-11T00:01:46Z")]  # previous day's delayed slot only
        result = resolve(current, runs, as_of=AS_OF)
        self.assertEqual(result, {"dispatch_required": "true", "canonical_slot": "2026-12-11T13:15:00Z",
                                  "coverage_run_id": "none"})

    def test_scheduled_run_in_slot_covers_it(self) -> None:
        result = resolve({"created_at": "2026-12-11T13:35:10Z"}, [run(7, "2026-12-11T13:20:00Z")], as_of=AS_OF)
        self.assertEqual(result["dispatch_required"], "false")
        self.assertEqual(result["coverage_run_id"], "7")

    def test_running_backup_dispatch_covers_it(self) -> None:
        runs = [run(8, "2026-12-11T13:36:00Z", event="workflow_dispatch", status="in_progress", conclusion=None)]
        self.assertEqual(resolve({"created_at": "2026-12-11T13:50:05Z"}, runs, as_of=AS_OF)["dispatch_required"], "false")

    def test_failed_run_does_not_cover_the_slot(self) -> None:
        runs = [run(9, "2026-12-11T13:20:00Z", conclusion="failure")]
        self.assertEqual(resolve({"created_at": "2026-12-11T13:35:00Z"}, runs, as_of=AS_OF)["dispatch_required"], "true")

    def test_human_dispatch_and_other_branches_do_not_count(self) -> None:
        runs = [
            run(10, "2026-12-11T13:20:00Z", event="workflow_dispatch", actor="someone"),
            run(11, "2026-12-11T13:21:00Z", branch="feature"),
            run(12, "2026-12-11T13:22:00Z", event="pull_request"),
        ]
        self.assertEqual(resolve({"created_at": "2026-12-11T13:35:00Z"}, runs, as_of=AS_OF)["dispatch_required"], "true")

    def test_preview_started_while_backup_waited_covers_the_slot(self) -> None:
        # Backup created 13:35, queued behind its concurrency group; an earlier
        # backup's preview started at 13:40 and the resolver runs at 13:59.
        runs = [run(13, "2026-12-11T13:40:00Z", event="workflow_dispatch", status="in_progress", conclusion=None)]
        result = resolve({"created_at": "2026-12-11T13:35:00Z"}, runs, as_of=AS_OF)
        self.assertEqual(result["dispatch_required"], "false")
        self.assertEqual(result["canonical_slot"], "2026-12-11T13:15:00Z")

    def test_slot_comes_from_backup_creation_not_execution_time(self) -> None:
        # Created at 13:50 for the 13:15 slot but executed after 19:15: still judged for 13:15.
        late = parse("2026-12-11T19:20:00Z")
        result = resolve({"created_at": "2026-12-11T13:50:00Z"}, [run(14, "2026-12-11T19:16:00Z")], as_of=late)
        self.assertEqual(result["canonical_slot"], "2026-12-11T13:15:00Z")
        self.assertEqual(result["dispatch_required"], "false")


class BackupWorkflowBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = BACKUP.read_text(encoding="utf-8")

    def test_backup_has_only_actions_write_and_no_publication_authority(self) -> None:
        for forbidden in (
            "contents:" + " write", "pull-requests:" + " write", "issues:" + " write", "git " + "push",
            "gh pr " + "create", "gh pr " + "merge", "repository_" + "dispatch", "secrets.",
        ):
            self.assertNotIn(forbidden, self.text)
        self.assertEqual(self.text.count("actions:" + " write"), 1)
        self.assertIn("permissions: {}", self.text)
        self.assertIn("persist-credentials: false", self.text)

    def test_backup_targets_only_the_live_preview_after_each_slot(self) -> None:
        self.assertIn("TARGET_WORKFLOW: collect-public-news-live.yml", self.text)
        self.assertEqual(self.text.count("gh workflow run"), 1)
        for cron in ("35 1,7,13,19 * * 1-5", "50 1,7,13,19 * * 1-5", "5 2,8,14,20 * * 1-5"):
            self.assertEqual(self.text.count(f"cron: '{cron}'"), 1, cron)
        self.assertIn("github.ref == 'refs/heads/main'", self.text)
        self.assertIn("steps.slot.outputs.dispatch_required == 'true'", self.text)
        self.assertIn("-f lookback_days=30", self.text)

    def test_preview_still_matches_the_backup_and_publication_binding(self) -> None:
        preview = PREVIEW.read_text(encoding="utf-8")
        publication = PUBLICATION.read_text(encoding="utf-8")
        self.assertIn('cron: "15 1,7,13,19 * * 1-5"', preview)
        self.assertIn("      sec_user_agent:\n", preview)
        self.assertIn("      lookback_days:\n", preview)
        self.assertTrue(preview.startswith("name: PPI public news live primary-source preview\n"))
        self.assertIn("      - PPI public news live primary-source preview\n", publication)
        self.assertIn("assert source['event'] in {'schedule', 'workflow_dispatch'}", publication)


if __name__ == "__main__":
    unittest.main()
