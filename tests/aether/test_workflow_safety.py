from repo_role import production_workflow_only
import json
import re
import subprocess

import yaml
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


@production_workflow_only
def test_push_runs_are_non_persistent_for_sleep_and_measurement():
    sleep = (ROOT / ".github/workflows/aether_sleep.yml").read_text(encoding="utf-8")
    measure = (ROOT / ".github/workflows/aether_measure.yml").read_text(encoding="utf-8")

    assert "github.event_name != 'push'" in sleep
    assert "github.event_name != 'push'" in measure
    assert "schedule:" in sleep and "workflow_dispatch:" in sleep
    assert "schedule:" in measure and "workflow_dispatch:" in measure


@production_workflow_only
def test_six_hourly_digest_never_queries_the_private_evolution_repository():
    digest = (ROOT / ".github/workflows/aether_six_hourly_digest.yml").read_text(encoding="utf-8")
    assert "ecooorg/Evolution_Lab" not in digest
    assert 'repo = "ecooorg/Aether_Reverse"' in digest
    assert "repos = [" not in digest
    assert "docs/ROADMAP.md" in digest
    assert "pull_request:" in digest
    assert "if: github.event_name != 'pull_request'" in digest


@production_workflow_only
def test_g5_activation_waits_for_full_nightly_acceptance_and_has_legacy_rollback():
    sleep = (ROOT / ".github/workflows/aether_sleep.yml").read_text(encoding="utf-8")
    assert "id: nightly-acceptance" in sleep
    assert "id: g5-finalize-final" in sleep
    assert "steps.nightly-acceptance.outcome" in sleep
    assert "pipeline_failure_runs_same_sha" in sleep
    assert "g5_iteration_report_for_run_count:" in sleep
    assert "g5_iteration_report_sha_mismatch" in sleep
    assert "if: always() && github.event_name != 'push' && steps.install-aether.outcome == 'success'" in sleep
    assert "id: g5-activation" in sleep
    assert "steps.g5-finalize-final.outcome == 'success'" in sleep
    assert "from aether.core.g5_activation import apply_g5_activation" in sleep
    assert "chore(aether): persist guarded G5 mode transition" in sleep
    assert "git add aether/state/g5_codelet_activation.json" in sleep
    assert "git add aether/config/settings.yaml" not in sleep
    activation = (ROOT / "aether/core/g5_activation.py").read_text(encoding="utf-8")
    assert "owner_authorization_ref" in activation
    assert "_OWNER_REF_RE" in activation
    assert "verify_owner_authorization_ref" in sleep
    assert "G5_OWNER_AUTHORIZATION_VERIFIED" in sleep


@production_workflow_only
def test_exact_sha_sleep_acceptance_dispatch_remains_available():
    ci = (ROOT / ".github/workflows/aether_ci.yml").read_text(encoding="utf-8")
    assert "sleep acceptance dispatch" in ci
    assert "full matrix acceptance" in ci
    assert "aether_sleep.yml/dispatches" in ci
    assert "Nightly sleep completed successfully for the exact dispatch SHA." in ci
    planner = (ROOT / "aether/core/planner.py").read_text(encoding="utf-8")
    assert "_repo_sha(ROOT)" in planner
    assert "measurement_target = Path(path).parent.as_posix()" in planner
    assert "target_must_be_directory" not in planner



@production_workflow_only
def test_preflight_is_the_aether_ci_python_and_repository_gate():
    workflow = (ROOT / ".github/workflows/aether_ci.yml").read_text(encoding="utf-8")
    script = (ROOT / "scripts/preflight.sh").read_text(encoding="utf-8")
    assert "pip install -r aether/requirements-dev.txt" in workflow
    assert "bash scripts/preflight.sh" in workflow
    for command in ("pytest -q tests/aether tests/reverse", "ruff check", "node tests/check-structure.mjs", "node tests/readiness-dashboard.mjs", "npm run format:check", "npm run size:check"):
        assert command in script



@production_workflow_only
def test_candidate_sandbox_excludes_private_state_and_host_dependencies():
    runner = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/aether_ci.yml").read_text(encoding="utf-8")
    assert "all(name not in os.environ" in workflow
    assert "GEMINI_API_KEY_9" in workflow
    assert "node_modules" in runner
    assert "name.startswith('.env')" in runner
    assert "Path(src).as_posix() == '/input/aether'" in runner
    assert "{'memory','state'}" in runner
    assert "shutil.copytree('/input','/workspace'" in runner



@production_workflow_only
def test_g5_finalizer_binds_one_report_to_the_exact_workflow_run_and_sha():
    sleep = (ROOT / ".github/workflows/aether_sleep.yml").read_text(encoding="utf-8")
    assert "RUN_ID: ${{ github.run_id }}" in sleep
    assert 'run_id = str(os.environ["RUN_ID"])' in sleep
    assert 'os.environ["GITHUB_SHA"]' in sleep
    assert 'payload.get("run_id") == run_id' in sleep
    assert 'payload["pipeline_failure_runs_same_sha"] = failures' in sleep
    assert 'raise RuntimeError("g5_iteration_report_for_run_missing")' in sleep
    assert "if: always() && github.event_name != 'push' && steps.install-aether.outcome == 'success'" in sleep



def test_package_queue_is_authoritative_and_append_only():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    queue = (ROOT / "NEXT.md").read_text(encoding="utf-8")
    headings = [
        line for line in queue.splitlines()
        if line.startswith("## Package ") and " — " in line
    ]
    assert len(headings) == 6
    assert [line.split(" — ", 1)[0] for line in headings] == [
        "## Package 1", "## Package 2", "## Package 3", "## Package 4", "## Package 5", "## Package 6",
    ]
    assert "maximum feasible number of independent verification iterations" in agents
    assert "Do not declare a package complete" in agents
    assert "the ordered package sequence is defined by `NEXT.md`" in agents
    assert "keeps the package status `blocked external`, never `done`" in agents
    assert "do not pull future-package tasks forward" in queue
    assert "48518198484" in queue
    assert "committed directly to `main`" in agents
    assert "Branches are permitted **only** for isolated tests" in agents
    assert "Append-only discoveries and verification iterations" in queue
    assert "evolution_enabled=false" in queue



def test_package_documents_share_the_authoritative_next_queue():
    for relative in (
        "README.md",
        "docs/ROADMAP.md",
        "docs/PRODUCT_AND_ITERATION_PLAN.md",
        "docs/ITERATION_READINESS.md",
        "docs/AETHER_GROUNDING_ROADMAP.md",
        "docs/AETHER_TRACE_ROADMAP.md",
        "docs/ARCHITECTURE.md",
        "docs/CAPABILITIES.md",
    ):
        document = (ROOT / relative).read_text(encoding="utf-8")
        assert "NEXT.md" in document, relative
    plan = (ROOT / "NEXT.md").read_text(encoding="utf-8")
    for task_id in ("P1.1", "P1.2", "P1.3", "P1.4", "P1.5", "T0-07", "T2-03", "Q-00", "Q-01", "Q-02", "Q-03", "Q-04", "Q-05", "Q-06", "Q-07", "Q-08", "Q-09", "Q-10", "R-02", "R-04", "R-20", "F-63", "F-64", "F-83", "F-86", "F-88", "G-01…G-10", "H-03/H-04/H-06/H-08", "H-05/H-07/H-10"):
        assert task_id in plan



def test_g5_iteration_report_carries_the_exact_source_sha():
    sleep_engine = (ROOT / "aether/core/sleep_engine.py").read_text(encoding="utf-8")
    assert '"repo_sha": os.getenv("GITHUB_SHA", "").strip().lower()' in sleep_engine



@production_workflow_only
def test_readiness_dashboard_harness_is_in_preflight_and_ci_syntax_checks():
    preflight = (ROOT / "scripts/preflight.sh").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/aether_ci.yml").read_text(encoding="utf-8")
    assert "node tests/readiness-dashboard.mjs" in preflight
    assert "node --check aether-ui/readiness.js" in workflow



def test_g6_installed_pwa_acceptance_is_recorded_as_owner_confirmed_pass():
    queue = (ROOT / "NEXT.md").read_text(encoding="utf-8")
    readiness = (ROOT / "aether-ui/readiness.html").read_text(encoding="utf-8")
    assert "Owner manually verified the installed PWA" in queue
    assert "explicit result received: PASS" in queue
    assert "ручную PWA-приёмку" in readiness
    assert "не предоставляет полномочий" in readiness



def test_g5_g6_g7_iteration_outcomes_are_in_telemetry_allowlist():
    database = (ROOT / "aether/storage/db.py").read_text(encoding="utf-8")
    for outcome in (
        "g5_codelet_shadow_iteration_report",
        "g6_grounding_iteration_report",
        "g7_storage_iteration_report",
    ):
        assert outcome in database



def test_package_one_documentation_matches_owner_acceptance_and_signing_state():
    queue = (ROOT / "NEXT.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs/ROADMAP.md").read_text(encoding="utf-8")
    plan = (ROOT / "docs/PRODUCT_AND_ITERATION_PLAN.md").read_text(encoding="utf-8")
    operations = (ROOT / "docs/AETHER_OPERATIONS.md").read_text(encoding="utf-8")
    grounding = (ROOT / "docs/AETHER_GROUNDING_ROADMAP.md").read_text(encoding="utf-8")

    assert "Owner manually verified the installed PWA" in queue
    assert "explicit result received: PASS" in queue
    assert "installed-PWA owner acceptance is manual and remains unrecorded" not in plan
    assert "owner OAuth/send/reply manual acceptance remains pending" not in roadmap
    assert "dedicated workflow that signs real scenario artifacts is not yet wired" not in operations
    assert "G6-05 PWA manual review remains open" not in grounding
    assert "source workflows do not yet emit the required `iteration-evidence.json` batches" in operations


@production_workflow_only
def test_controlled_test_evolution_keeps_history_and_uses_extended_bounded_cap():
    runner = (ROOT / "aether/scripts/run_test_evolution.py").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    assert "MAX_ATTEMPTS = 147" in runner
    assert "run_trial = attempts < 147" in workflow
    assert "github.repository == 'ecooorg/Aether_Reverse'" in workflow
    assert '"attempt_history": history[-MAX_ATTEMPTS:]' in runner
    assert '"global_evolution_enabled": False' in runner


@production_workflow_only
def test_sleep_pipeline_propagates_python_failures_and_only_counts_dispatch_failures():
    sleep = (ROOT / ".github/workflows/aether_sleep.yml").read_text(encoding="utf-8")
    assert "set -o pipefail" in sleep
    assert sleep.count('.event == "workflow_dispatch"') == 2
    assert '.conclusion == "cancelled"' not in sleep


@production_workflow_only
def test_controlled_trial_guard_allows_only_remaining_cumulative_attempts():
    workflow = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    assert "run_trial = attempts < 147" in workflow
    assert "complete = state.get(\"complete\") is True" not in workflow


@production_workflow_only
def test_evolution_sandbox_installs_the_python_test_dependencies_it_executes():
    dockerfile = (ROOT / ".github/docker/aether-evolution-sandbox.Dockerfile").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    assert "aether/requirements-dev.txt" not in workflow
    assert "COPY aether/requirements.lock /tmp/aether-requirements.txt" in dockerfile
    assert "pip install --no-cache-dir -r /tmp/aether-requirements.txt pytest==9.0.2" in dockerfile


@production_workflow_only
def test_evolution_trial_builds_cli_and_seeds_seven_real_baseline_observations():
    workflow = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    assert "npm run build" in workflow
    assert "python -B tests/aether/corpus/build_corpus.py" in workflow
    assert "for index in range(7)" in workflow
    assert "run_controlled_suite()" in workflow
    assert "aether/memory/memory.db" in workflow


@production_workflow_only
def test_controlled_baseline_steps_disable_bytecode_worktree_noise():
    workflow = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    assert "PYTHONDONTWRITEBYTECODE: \"1\"" in workflow
    assert "python -B tests/aether/corpus/build_corpus.py" in workflow
    assert "python -B - <<'PY'" in workflow


def test_evolution_sandbox_runs_build_and_test_suites_in_one_container():
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    assert "def _validate_sandbox_tree(workspace):" in source
    assert '["npm", "run", "build"]' in source
    assert '["npm", "test"]' in source
    assert '["python", "-m", "pytest", "-q", "tests/aether", "tests/reverse"]' in source
    assert "baseline_validation=_baseline_validation_with_cache(baseline_root,head,test_mode)" in source
    assert "candidate_validation=_validate_sandbox_tree(worktree)" in source


@production_workflow_only
def test_gemini_workflows_inject_primary_and_all_six_fallback_secrets():
    evolution = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    smoke = (ROOT / ".github/workflows/aether_gemini_smoke.yml").read_text(encoding="utf-8")
    pulse = (ROOT / ".github/workflows/aether_pulse.yml").read_text(encoding="utf-8")
    sleep = (ROOT / ".github/workflows/aether_sleep.yml").read_text(encoding="utf-8")
    for name in (
        "GEMINI_API_KEY", "GEMINI_API_KEY_4", "GEMINI_API_KEY_5",
        "GEMINI_API_KEY_6", "GEMINI_API_KEY_7", "GEMINI_API_KEY_8", "GEMINI_API_KEY_9",
    ):
        mapping = f"{name}: ${{{{ secrets.{name} }}}}"
        assert mapping in evolution
        assert mapping in smoke
        assert mapping in pulse
        assert mapping in sleep



def _push_path_list(workflow: str, key: str) -> list[str]:
    lines = workflow.splitlines()
    start = next(index for index, line in enumerate(lines) if line.strip() == f"{key}:")
    paths = []
    for line in lines[start + 1:]:
        stripped = line.strip()
        if not stripped.startswith("- "):
            break
        paths.append(stripped[2:].strip("'\""))
    return paths


def _route_script() -> str:
    workflow = yaml.safe_load((ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8"))
    step = next(item for item in workflow["jobs"]["route"]["steps"] if item.get("id") == "route")
    script = step["run"]
    return script[script.index("<<'PY'\n") + len("<<'PY'\n"):script.rindex("PY")]


def _route(monkeypatch, tmp_path, event, changed=None, before="a" * 40, extra_env=None, cwd=None):
    """Execute the embedded route script in-process with a stubbed ``gh`` call.

    The evolution sandbox mounts /tmp noexec, so the stub must not be an executable file.
    """
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        if changed is None:
            raise FileNotFoundError("gh")
        return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(changed), stderr="")

    output = tmp_path / f"out-{len(list(tmp_path.iterdir()))}"
    output.write_text("", encoding="utf-8")
    monkeypatch.chdir(cwd or ROOT)
    monkeypatch.setattr(subprocess, "run", fake_run)
    for key, value in {"EVENT_NAME": event, "BEFORE": before, "AFTER": "b" * 40,
                       "GITHUB_REPOSITORY": "ecooorg/Aether_Reverse", "GITHUB_OUTPUT": str(output),
                       **(extra_env or {})}.items():
        monkeypatch.setenv(key, value)
    exec(compile(_route_script(), "route", "exec"), {"__name__": "__main__"})
    monkeypatch.undo()
    assert all(argv[:2] == ["gh", "api"] for argv in calls)
    return output.read_text(encoding="utf-8").strip()


@production_workflow_only
def test_controlled_evolution_route_skips_pushes_that_already_queue_sleep(monkeypatch, tmp_path):
    """WF-01: such pushes chain the attempt after sleep instead of a third lock arrival."""
    assert _route(monkeypatch, tmp_path, "push", ["docs/ROADMAP.md", "package.json"]) == "run=true"
    assert _route(monkeypatch, tmp_path, "push", ["docs/ROADMAP.md", "aether/core/evolution.py"]) == "run=false"
    assert _route(monkeypatch, tmp_path, "push", [".github/workflows/aether_sleep.yml"]) == "run=false"
    assert _route(monkeypatch, tmp_path, "push", None) == "run=false"
    assert _route(monkeypatch, tmp_path, "push", ["README.md"], before="0" * 40) == "run=false"
    for event in ("workflow_run", "schedule", "workflow_dispatch"):
        assert _route(monkeypatch, tmp_path, event, None) == "run=true"


@production_workflow_only
def test_controlled_evolution_takes_the_cognitive_lock_only_when_it_runs():
    evolution_text = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    evolution = yaml.safe_load(evolution_text)
    sleep = (ROOT / ".github/workflows/aether_sleep.yml").read_text(encoding="utf-8")
    measure = (ROOT / ".github/workflows/aether_measure.yml").read_text(encoding="utf-8")
    assert "concurrency" not in evolution
    job = evolution["jobs"]["controlled-test-evolution"]
    assert job["concurrency"] == {"group": "aether-cognitive-lock", "cancel-in-progress": False}
    assert job["needs"] == "route" and "needs.route.outputs.run == 'true'" in job["if"]
    assert "github.actor == 'ecooorg'" in job["if"]
    assert "github.event.workflow_run.event == 'push'" in job["if"]
    assert evolution[True]["workflow_run"]["workflows"] == ["Aether sleep", "Aether controlled test evolution"]
    assert evolution["jobs"]["route"]["permissions"] == {"contents": "read"}
    assert "run_trial = attempts < 147" in evolution_text
    measure_core = {path for path in _push_path_list(measure, "paths") if path.startswith(("aether/core", "tests/aether/**"))}
    assert measure_core <= set(_push_path_list(sleep, "paths"))
    for workflow in (sleep, measure):
        assert "group: aether-cognitive-lock" in workflow and "cancel-in-progress: false" in workflow


def test_workflows_do_not_pin_reviewed_node20_action_releases():
    """WF-02: these pinned releases declared `using: node20` and were forced onto Node 24 by the runner."""
    node20_pins = (
        "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
        "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
    )
    for workflow in sorted((ROOT / ".github/workflows").glob("*.yml")):
        text = workflow.read_text(encoding="utf-8")
        for pin in node20_pins:
            assert pin not in text, f"{workflow.name} still pins {pin}"
        for line in text.splitlines():
            if "uses: actions/setup-python@" in line or "uses: actions/upload-artifact@" in line:
                reference = line.split("@", 1)[1].split()[0]
                assert len(reference) == 40 and all(char in "0123456789abcdef" for char in reference), line


def test_only_the_models_available_to_the_owner_keys_are_configured():
    """Owner statement (2026-12-11): the keys can use only these two models."""
    available = {"gemini-3.5-flash-lite", "gemini-3.1-flash-lite"}
    settings = yaml.safe_load((ROOT / "aether/config/settings.yaml").read_text(encoding="utf-8"))
    assert {settings["runtime"]["fast_model"], settings["runtime"]["deep_model"]} <= available
    assert settings["security"]["evolution_enabled"] is False
    assert settings["security"]["critic_min_score"] == 0.70
    for workflow in (ROOT / ".github/workflows").glob("*.yml"):
        for line in workflow.read_text(encoding="utf-8").splitlines():
            if "MODEL_CASCADE_" not in line or ":" not in line:
                continue
            names = set(re.findall(r"gemini-[0-9][\w.\-]*", line))
            assert names <= available, (workflow.name, line.strip())


@production_workflow_only
def test_evidence_commit_keeps_state_every_attempt_but_the_database_only_sometimes():
    workflow = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    step = workflow.split("name: Persist test-evolution evidence only", 1)[1].split("name: Publish trial outcome", 1)[0]
    assert "git add -A aether/state\n" in step
    assert "git add -A aether/state aether/memory" not in step
    assert 'if [ "$keep_db" = "yes" ]; then' in step and "attempts % 10 == 0" in step
    assert 'passed = (state.get("remote_checks") or {}).get("ok") is True' in step
    assert "git restore --worktree --staged -- aether/memory" in step
    assert "aether/memory/memory.db" in workflow.split("name: Persist test-evolution evidence only")[0]
    # The step must still be valid YAML with the heredoc inside the run block.
    assert yaml.safe_load(workflow)["jobs"]["controlled-test-evolution"]["steps"]



def _chain(monkeypatch, tmp_path, conclusion, history, attempts, run_id=4242):
    case = tmp_path / f"case-{len(list(tmp_path.iterdir()))}"
    (case / "aether" / "state").mkdir(parents=True)
    (case / "aether" / "state" / "test_evolution_trial.json").write_text(
        json.dumps({"attempt_count": attempts, "workflow_run_id": run_id,
                    "attempt_history": [{"status": status} for status in history]}), encoding="utf-8")
    env = {"TRIGGER_WORKFLOW": "Aether controlled test evolution", "TRIGGER_CONCLUSION": conclusion,
           "TRIGGER_RUN_ID": "4242"}
    return _route(monkeypatch, tmp_path, "workflow_run", None, extra_env=env, cwd=case)


@production_workflow_only
def test_controlled_evolution_chains_only_after_a_successful_attempt_with_budget_and_progress(monkeypatch, tmp_path):
    """A finished attempt starts the next one; failure, an exhausted budget or three failed attempts stop the chain."""
    ok = ["rolled_back", "test_validated", "rolled_back"]
    assert _chain(monkeypatch, tmp_path, "success", ok, 90) == "run=true"
    assert _chain(monkeypatch, tmp_path, "failure", ok, 90) == "run=false"
    assert _chain(monkeypatch, tmp_path, "cancelled", ok, 90) == "run=false"
    assert _chain(monkeypatch, tmp_path, "success", ok, 147) == "run=false"
    assert _chain(monkeypatch, tmp_path, "success", ["rolled_back"] * 3, 90) == "run=false"
    assert _chain(monkeypatch, tmp_path, "success", ["rolled_back", "rolled_back"], 90) == "run=true"
    assert _chain(monkeypatch, tmp_path, "success", ok, 90, run_id=1) == "run=false"
    missing = tmp_path / "empty"
    missing.mkdir()
    env = {"TRIGGER_WORKFLOW": "Aether controlled test evolution", "TRIGGER_CONCLUSION": "success", "TRIGGER_RUN_ID": "4242"}
    assert _route(monkeypatch, tmp_path, "workflow_run", None, extra_env=env, cwd=missing) == "run=false"
    sleep_env = {"TRIGGER_WORKFLOW": "Aether sleep", "TRIGGER_CONCLUSION": "failure"}
    assert _route(monkeypatch, tmp_path, "workflow_run", None, extra_env=sleep_env) == "run=true"


@production_workflow_only
def test_controlled_evolution_route_checks_out_the_state_file_it_reads_and_never_dispatches():
    text = (ROOT / ".github/workflows/aether_test_evolution.yml").read_text(encoding="utf-8")
    route = yaml.safe_load(text)["jobs"]["route"]
    checkout = next(step for step in route["steps"] if str(step.get("uses", "")).startswith("actions/checkout"))
    assert "/aether/state/test_evolution_trial.json" in checkout["with"]["sparse-checkout"]
    assert checkout["with"]["sparse-checkout-cone-mode"] is False and route["permissions"] == {"contents": "read"}
    assert "gh workflow run" not in text and "workflow_dispatch" in text.split("jobs:")[0]
