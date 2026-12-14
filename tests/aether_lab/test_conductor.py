import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aether_lab import conductor

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
CONFIG = dict(conductor.DEFAULTS)


def run(minutes_ago, status="completed", conclusion="success", number=1):
    created = (NOW - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": number, "status": status, "conclusion": conclusion, "created_at": created, "updated_at": created, "head_branch": "main"}


def decide(runs=(), summary=None, event="schedule", disabled=False, force=False, recover=False, **config):
    return conductor.decide({**CONFIG, **config}, list(runs), summary or {"entries": 10}, NOW, event, disabled, force, recover)


class DecisionTests(unittest.TestCase):
    def test_it_starts_a_bounded_session_when_idle(self):
        result = decide([run(200)])
        self.assertEqual(result["action"], "start")
        self.assertEqual(result["session"], {"max_experiments": 6, "duration_hours": 3})

    def test_it_never_starts_while_a_worker_is_active(self):
        for status in ("queued", "in_progress", "waiting"):
            self.assertEqual(decide([run(5, status=status, conclusion=None)])["action"], "skip")
        self.assertEqual(decide([run(5, status="in_progress", conclusion=None)], force=True)["action"], "skip")

    def test_the_minimum_gap_delays_the_next_session_but_not_a_forced_one(self):
        """Owner decision 2026-12-14: one session per hour while the lab is being corrected."""
        self.assertEqual(decide([run(20)], min_gap_minutes=60)["action"], "skip")
        self.assertIn("minimum gap", decide([run(20)], min_gap_minutes=60)["reason"])
        self.assertEqual(decide([run(61)], min_gap_minutes=60)["action"], "start")
        self.assertEqual(decide([run(20)], min_gap_minutes=60, force=True)["action"], "start")
        self.assertEqual(decide([run(1)])["action"], "start")  # default gap 0: unchanged behaviour

    def test_the_committed_configuration_runs_back_to_back_until_the_freeze(self):
        """Owner decision 2026-12-14: no gap between sessions, then the lab is frozen (successor: Aether_Lab)."""
        config = conductor.parse_config((ROOT / ".github" / "lab-conductor.json").read_text(encoding="utf-8"))
        self.assertEqual((config["min_gap_minutes"], config["stop_at"]), (0, "2026-12-15T15:42:00Z"))

    def test_after_stop_at_nothing_starts_not_even_forced_and_the_watchdog_stops(self):
        config = dict(conductor.DEFAULTS, stop_at="2026-12-12T11:00:00Z")
        for force in (False, True):
            decision = conductor.decide(config, [run(90)], {}, NOW, "schedule", False, force)
            self.assertEqual(decision["action"], "skip")
            self.assertIn("frozen", decision["reason"])
            self.assertFalse(decision["rearm_watchdog"])
        before = dict(conductor.DEFAULTS, stop_at="2026-12-13T00:00:00Z")
        self.assertEqual(conductor.decide(before, [run(90)], {}, NOW, "schedule", False, False)["action"], "start")
        for bad in (json.dumps(dict(conductor.DEFAULTS, stop_at=5)), json.dumps(dict(conductor.DEFAULTS, stop_at="soon"))):
            with self.assertRaises(conductor.ConfigError):
                conductor.parse_config(bad)

    def test_switches_stop_it(self):
        self.assertIn("variable", decide(disabled=True)["reason"])
        self.assertIn("lab-conductor.json", decide(enabled=False)["reason"])
        self.assertEqual(decide(disabled=True, force=True)["action"], "skip")

    def test_a_status_refresh_never_starts_anything(self):
        self.assertEqual(decide(event="workflow_run")["action"], "skip")
        self.assertEqual(decide(event="workflow_run", force=True)["action"], "skip")

    def test_a_manual_stop_pauses_until_forced(self):
        runs = [run(60, conclusion="cancelled", number=2), run(200, number=1)]
        self.assertIn("cancelled", decide(runs)["reason"])
        self.assertEqual(decide(runs, force=True)["action"], "start")

    def test_a_failure_streak_pauses_until_forced_and_success_resets_it(self):
        failed = [run(60 * i, conclusion="failure", number=i) for i in range(1, 4)]
        self.assertEqual(decide(failed)["action"], "skip")
        self.assertEqual(decide(failed, force=True)["action"], "start")
        self.assertEqual(decide(failed[:2])["action"], "start")
        healed = [run(30, number=9)] + failed
        self.assertEqual(decide(healed)["action"], "start")
        self.assertEqual(decide(healed)["facts"]["failure_streak"], 0)

    def test_the_watchdog_recovers_one_probe_per_cooldown_after_a_failure_streak(self):
        failed = [run(30 + 10 * i, conclusion="failure", number=i) for i in range(1, 4)]  # newest finished 40 minutes ago
        self.assertEqual(decide(failed)["action"], "skip")  # no recover flag: the old rule holds
        probe = decide(failed, recover=True)
        self.assertEqual(probe["action"], "start")
        self.assertIn("recovery probe", probe["reason"])
        fresh = [run(5, conclusion="failure", number=9)] + failed  # a failure only 5 minutes ago: wait for the cooldown
        self.assertEqual(decide(fresh, recover=True)["action"], "skip")
        self.assertEqual(decide([run(5, status="in_progress", conclusion=None)] + failed, recover=True)["action"], "skip")

    def test_recovery_gives_up_at_the_cap_and_never_overrides_a_manual_stop_or_a_budget(self):
        many = [run(30 + 10 * i, conclusion="failure", number=i) for i in range(1, conductor.RECOVER_STREAK_CAP + 1)]
        gave_up = decide(many, recover=True)
        self.assertEqual(gave_up["action"], "skip")
        self.assertIn("gave up", gave_up["reason"])
        self.assertFalse(gave_up["rearm_watchdog"])
        stopped = [run(60, conclusion="cancelled", number=5)] + [run(100 + i, conclusion="failure", number=i) for i in range(3)]
        self.assertEqual(decide(stopped, recover=True)["action"], "skip")
        failed = [run(30 + 10 * i, conclusion="failure", number=i) for i in range(1, 4)]
        self.assertEqual(decide(failed, recover=True, summary={"entries": conductor.DEFAULTS["max_ledger_entries"]})["action"], "skip")
        self.assertEqual(decide(failed, recover=True, disabled=True)["action"], "skip")

    def test_the_watchdog_keeps_watching_only_while_the_laboratory_should_run(self):
        self.assertTrue(decide([run(30)])["rearm_watchdog"])
        self.assertTrue(decide([run(30, conclusion="failure")] * 3)["rearm_watchdog"])  # a streak is what it is there for
        self.assertFalse(decide([run(30)], disabled=True)["rearm_watchdog"])
        self.assertFalse(decide([run(30)], enabled=False)["rearm_watchdog"])
        self.assertFalse(decide([run(30, conclusion="cancelled")])["rearm_watchdog"])
        self.assertFalse(decide([run(30)], summary={"entries": conductor.DEFAULTS["max_ledger_entries"]})["rearm_watchdog"])

    def test_cancelled_runs_do_not_count_as_failures(self):
        runs = [run(10, conclusion="failure", number=1), run(20, conclusion="cancelled", number=2), run(30, conclusion="failure", number=3)]
        self.assertEqual(conductor.worker_facts(runs, NOW)["failure_streak"], 2)

    def test_budgets_apply_even_when_forced(self):
        many = [run(10 + i, number=i) for i in range(conductor.DEFAULTS["max_worker_runs_per_24h"])]
        self.assertIn("daily", decide(many)["reason"])
        self.assertEqual(decide(many, force=True)["action"], "skip")
        self.assertEqual(decide(summary={"entries": conductor.DEFAULTS["max_ledger_entries"]})["action"], "skip")
        self.assertEqual(decide(summary={"entries": conductor.DEFAULTS["max_ledger_entries"]}, force=True)["action"], "skip")
        self.assertEqual(decide([run(60 * 25 + i, number=i) for i in range(60)])["action"], "start")  # older than 24 h

    def test_other_branches_are_ignored_and_junk_summaries_are_safe(self):
        other = dict(run(5, status="in_progress", conclusion=None), head_branch="feature")
        self.assertEqual(decide([other])["action"], "start")
        self.assertEqual(decide(summary={"entries": "many"})["facts"]["ledger_entries"], 0)
        self.assertEqual(conductor.decide(CONFIG, [], [], NOW, "schedule", False, False)["action"], "start")


class ConfigTests(unittest.TestCase):
    def test_the_committed_configuration_is_valid_and_matches_the_defaults(self):
        text = (ROOT / conductor.CONFIG_PATH).read_text(encoding="utf-8")
        committed = conductor.parse_config(text)
        # stop_at freezes the lab after its last back-to-back run (owner decision 2026-12-14); every other limit is the default
        self.assertEqual({k: v for k, v in committed.items() if k != "stop_at"},
                         {k: v for k, v in conductor.DEFAULTS.items() if k != "stop_at"})

    def test_bad_configurations_are_refused(self):
        good = dict(conductor.DEFAULTS)
        for bad in ("not json", "[]", json.dumps({**good, "extra": 1}), json.dumps({k: v for k, v in good.items() if k != "enabled"}),
                    json.dumps({**good, "enabled": "yes"}), json.dumps({**good, "duration_hours": 0}),
                    json.dumps({**good, "duration_hours": 7}), json.dumps({**good, "experiments_per_session": True}),
                    json.dumps({**good, "max_worker_runs_per_24h": 1001}), json.dumps({**good, "max_failure_streak": "3"})):
            with self.assertRaises(conductor.ConfigError, msg=bad):
                conductor.parse_config(bad)

    def test_an_invalid_file_leaves_the_conductor_off(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "c.json").write_text("{}")
            code = conductor.main(["--config", str(root / "c.json"), "--decision-out", str(root / "d.json"), "--status-out", str(root / "s.json")])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads((root / "d.json").read_text())["action"], "skip")


class StatusTests(unittest.TestCase):
    def test_status_summarises_ci_runs_and_the_ledger(self):
        summary = {"entries": 19, "by_target": {"unique_sorted": {"entries": 14, "accepted": 12, "rejected": 2, "failed": 0,
                                                                 "best_speedup_min": 55.7, "last_status": "accepted", "secret": "x"}}}
        checks = [{"id": 1, "name": "Aether CI", "head_sha": "a" * 40, "status": "completed", "conclusion": "failure", "created_at": "2026-12-12T08:00:00Z"},
                  {"id": 2, "name": "Aether CI", "head_sha": "b" * 40, "status": "completed", "conclusion": "success", "created_at": "2026-12-12T09:00:00Z"}]
        decision = decide([run(30)], summary)
        status = conductor.build_status(decision, [run(30)], checks, summary, "b" * 40, NOW)
        self.assertEqual(status["schema"], conductor.SCHEMA)
        self.assertEqual(status["generated_at"], "2026-12-12T12:00:00Z")
        self.assertEqual([c["run_id"] for c in status["ci_on_main"]], [2])
        self.assertEqual(status["ledger"]["entries"], 19)
        self.assertNotIn("secret", status["ledger"]["by_target"]["unique_sorted"])
        self.assertEqual(status["decision"]["action"], "start")

    def test_command_line_writes_both_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "runs.json").write_text(json.dumps([run(90)]))
            code = conductor.main(["--runs", str(root / "runs.json"), "--now", "2026-12-12T12:00:00Z", "--config", str(ROOT / conductor.CONFIG_PATH),
                                   "--decision-out", str(root / "d.json"), "--status-out", str(root / "s.json")])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads((root / "d.json").read_text())["action"], "start")
            self.assertEqual(json.loads((root / "s.json").read_text())["schema"], conductor.SCHEMA)


CONDUCTOR = (ROOT / ".github/workflows/lab-conductor.yml").read_text(encoding="utf-8")


class WorkflowTests(unittest.TestCase):
    def test_triggers_are_schedule_status_refresh_and_manual(self):
        self.assertIn('cron: "7,37 * * * *"', CONDUCTOR)  # every 30 minutes (owner 2026-12-12)
        self.assertIn('workflows: ["Aether CI"]', CONDUCTOR)
        self.assertIn("branches: [main]", CONDUCTOR)
        self.assertNotIn("pull_request", CONDUCTOR)

    def test_it_runs_trusted_main_code_and_never_candidate_code(self):
        self.assertIn("ref: main", CONDUCTOR)
        self.assertIn("persist-credentials: false", CONDUCTOR)
        self.assertNotRegex(CONDUCTOR, r"download-artifact|aether_lab\.session|aether_lab\.agent|--force-with-lease|gh pr merge")

    def test_inputs_reach_the_shell_only_through_the_environment(self):
        for line in CONDUCTOR.splitlines():
            if line.strip().startswith(("run:", "python -m", "gh ")):
                self.assertNotIn("${{ inputs", line)
        self.assertIn("FORCE: ${{ inputs.force }}", CONDUCTOR)
        self.assertIn("vars.LAB_CONDUCTOR_DISABLED", CONDUCTOR)

    def test_it_dispatches_only_the_worker_and_the_watchdog(self):
        self.assertEqual(len(re.findall(r"gh workflow run ", CONDUCTOR)), 3)  # worker, watchdog and (owner request 2026-12-13) the read-only health check
        self.assertIn("gh workflow run lab-session-worker.yml", CONDUCTOR)
        self.assertIn("gh workflow run lab-watchdog.yml", CONDUCTOR)
        self.assertIn("gh workflow run health-check.yml", CONDUCTOR)
        self.assertIn("cycle_number=1", CONDUCTOR)
        self.assertIn("RECOVER: ${{ inputs.recover }}", CONDUCTOR)


WATCHDOG = (ROOT / ".github/workflows/lab-watchdog.yml").read_text(encoding="utf-8")


class WatchdogWorkflowTests(unittest.TestCase):
    def test_it_is_manual_only_and_has_no_schedule_to_depend_on(self):
        self.assertIn("workflow_dispatch:", WATCHDOG)
        self.assertNotRegex(WATCHDOG, r"\n  (schedule|push|pull_request|workflow_run):")

    def test_it_runs_trusted_main_code_with_the_least_permissions(self):
        self.assertIn("ref: main", WATCHDOG)
        self.assertIn("persist-credentials: false", WATCHDOG)
        self.assertIn("contents: read", WATCHDOG)
        self.assertNotIn("contents: write", WATCHDOG)
        self.assertNotRegex(WATCHDOG, r"download-artifact|aether_lab\.session|aether_lab\.agent|\$\{\{ inputs")

    def test_it_dispatches_only_the_conductor_and_itself_and_never_overlaps(self):
        self.assertEqual(sorted(re.findall(r"gh workflow run (\S+)", WATCHDOG)), ["lab-conductor.yml", "lab-watchdog.yml"])
        self.assertIn("-f recover=true", WATCHDOG)
        self.assertIn("group: aether-lab-watchdog", WATCHDOG)
        self.assertIn("cancel-in-progress: false", WATCHDOG)

    def test_actions_are_pinned(self):
        for line in WATCHDOG.splitlines():
            if "uses:" in line:
                self.assertRegex(line, r"@[0-9a-f]{40}\b")

    def test_status_is_published_to_its_own_branch_only(self):
        self.assertIn("HEAD:lab-status", CONDUCTOR)
        self.assertNotRegex(CONDUCTOR, r"HEAD:(main|lab-ledger)")

    def test_actions_are_pinned(self):
        for line in CONDUCTOR.splitlines():
            if "uses:" in line:
                self.assertRegex(line, r"@[0-9a-f]{40}\b")


if __name__ == "__main__":
    unittest.main()
