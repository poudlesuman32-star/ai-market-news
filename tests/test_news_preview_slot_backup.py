import unittest
from pathlib import Path

from scripts.news_preview_slot_backup import latest_slot, parse, resolve

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / ".github/workflows/news-preview-slot-backup.yml"
PREVIEW = ROOT / ".github/workflows/collect-public-news-live.yml"
CANDIDATE = ROOT / ".github/workflows/collect-public-news-live-auto.yml"
PUBLICATION = ROOT / ".github/workflows/ppi-r9-automated-publication.yml"
AS_OF = parse("2026-12-11T13:59:00Z")
BOT = "github-actions[bot]"


def run(run_id, created, *, event="schedule", status="completed", conclusion="success",
        actor="poudlesuman32-star", branch="main"):
    return {"id": run_id, "created_at": created, "event": event, "status": status,
            "conclusion": conclusion, "actor": {"login": actor}, "head_branch": branch}


def check(created, previews=(), candidates=(), as_of=AS_OF):
    return resolve({"created_at": created}, list(previews), list(candidates), as_of=as_of)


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
        result = check("2026-12-11T13:35:10Z", previews=[run(1, "2026-12-11T00:01:46Z")])
        self.assertEqual(result, {"dispatch_required": "true", "canonical_slot": "2026-12-11T13:15:00Z",
                                  "coverage_run_id": "none"})

    def test_scheduled_preview_covers_the_slot(self) -> None:
        result = check("2026-12-11T13:35:10Z", previews=[run(7, "2026-12-11T13:20:00Z")])
        self.assertEqual((result["dispatch_required"], result["coverage_run_id"]), ("false", "7"))
        running = run(8, "2026-12-11T13:20:00Z", status="in_progress", conclusion=None)
        self.assertEqual(check("2026-12-11T13:35:10Z", previews=[running])["dispatch_required"], "false")

    def test_failed_scheduled_preview_does_not_cover_the_slot(self) -> None:
        result = check("2026-12-11T13:35:00Z", previews=[run(9, "2026-12-11T13:20:00Z", conclusion="failure")])
        self.assertEqual(result["dispatch_required"], "true")

    def test_dispatched_preview_does_not_cover_the_slot(self) -> None:
        # A GITHUB_TOKEN-dispatched preview never emits workflow_run, so it cannot publish.
        bot_preview = run(10, "2026-12-11T13:20:00Z", event="workflow_dispatch", actor=BOT)
        self.assertEqual(check("2026-12-11T13:35:00Z", previews=[bot_preview])["dispatch_required"], "true")

    def test_earlier_backup_candidate_covers_the_slot_even_if_it_failed(self) -> None:
        for status, conclusion in (("in_progress", None), ("completed", "success"), ("completed", "failure")):
            with self.subTest(conclusion=conclusion):
                attempt = run(11, "2026-12-11T13:36:00Z", event="workflow_dispatch", actor=BOT,
                              status=status, conclusion=conclusion)
                self.assertEqual(check("2026-12-11T13:50:05Z", candidates=[attempt])["dispatch_required"], "false")

    def test_cancelled_or_untrusted_candidates_do_not_cover_the_slot(self) -> None:
        candidates = [
            run(12, "2026-12-11T13:36:00Z", event="workflow_dispatch", actor=BOT, conclusion="cancelled"),
            run(13, "2026-12-11T13:37:00Z", event="workflow_dispatch", actor="someone"),
            run(14, "2026-12-11T13:38:00Z", event="workflow_dispatch", actor=BOT, branch="feature"),
            run(15, "2026-12-11T13:10:00Z", event="workflow_dispatch", actor=BOT),  # before the slot
        ]
        self.assertEqual(check("2026-12-11T13:50:05Z", candidates=candidates)["dispatch_required"], "true")

    def test_run_started_while_backup_waited_covers_the_slot(self) -> None:
        # Backup created 13:35, queued behind its concurrency group; an earlier
        # backup's candidate started at 13:40 and this resolver runs at 13:59.
        attempt = run(16, "2026-12-11T13:40:00Z", event="workflow_dispatch", actor=BOT, status="in_progress", conclusion=None)
        result = check("2026-12-11T13:35:00Z", candidates=[attempt])
        self.assertEqual((result["dispatch_required"], result["canonical_slot"]), ("false", "2026-12-11T13:15:00Z"))

    def test_slot_comes_from_backup_creation_not_execution_time(self) -> None:
        late = parse("2026-12-11T19:20:00Z")
        result = check("2026-12-11T13:50:00Z", previews=[run(17, "2026-12-11T19:16:00Z")], as_of=late)
        self.assertEqual((result["canonical_slot"], result["dispatch_required"]), ("2026-12-11T13:15:00Z", "false"))


class BackupWorkflowBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = BACKUP.read_text(encoding="utf-8")

    def test_backup_has_only_actions_write_and_no_publication_authority(self) -> None:
        for forbidden in (
            "contents:" + " write", "pull-requests:" + " write", "issues:" + " write", "git " + "push",
            "gh pr " + "create", "gh pr " + "merge", "repository_" + "dispatch", "secrets.", "vars.",
            "ppi-r9-automated-publication",
        ):
            self.assertNotIn(forbidden, self.text)
        self.assertEqual(self.text.count("actions:" + " write"), 1)
        self.assertIn("permissions: {}", self.text)
        self.assertIn("persist-credentials: false", self.text)

    def test_backup_dispatches_only_the_explicit_candidate_after_each_slot(self) -> None:
        self.assertIn("PREVIEW_WORKFLOW: collect-public-news-live.yml", self.text)
        self.assertIn("TARGET_WORKFLOW: collect-public-news-live-auto.yml", self.text)
        self.assertEqual(self.text.count("gh workflow run"), 1)
        self.assertIn('gh workflow run "$TARGET_WORKFLOW"', self.text)
        for cron in ("35 1,7,13,19 * * 1-5", "50 1,7,13,19 * * 1-5", "5 2,8,14,20 * * 1-5"):
            self.assertEqual(self.text.count(f"cron: '{cron}'"), 1, cron)
        self.assertIn("github.ref == 'refs/heads/main'", self.text)
        self.assertIn("steps.slot.outputs.dispatch_required == 'true'", self.text)
        self.assertIn("-f lookback_days=30", self.text)

    def test_targets_still_match_the_publication_binding(self) -> None:
        preview = PREVIEW.read_text(encoding="utf-8")
        candidate = CANDIDATE.read_text(encoding="utf-8")
        publication = PUBLICATION.read_text(encoding="utf-8")
        self.assertIn('cron: "15 1,7,13,19 * * 1-5"', preview)
        self.assertTrue(preview.startswith("name: PPI public news live primary-source preview\n"))
        self.assertIn("      - PPI public news live primary-source preview\n", publication)
        # The candidate defaults its SEC user agent to the repository variable and
        # hands its own run to publication by workflow_dispatch.
        self.assertTrue(candidate.startswith("name: PPI automated read-only live primary-source candidate\n"))
        self.assertIn("inputs.sec_user_agent || vars.PPI_SEC_USER_AGENT", candidate)
        self.assertIn("actions/workflows/ppi-r9-automated-publication.yml/dispatches", candidate)
        self.assertIn("assert source['name'] == 'PPI automated read-only live primary-source candidate'", publication)


if __name__ == "__main__":
    unittest.main()
