import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from aether_lab import proposals

if os.environ.get(proposals.NESTED):
    raise unittest.SkipTest("running inside a verification copy: the proposal is already applied there")

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ("def first_item_or_zero(values: list[int]) -> int:\n    result: list[int] = []\n    for value in values:\n"
            "        result.append(value)\n    if result:\n        return result[0]\n    return 0\n")
FAST = "def first_item_or_zero(values: list[int]) -> int:\n    if values:\n        return values[0]\n    return 0\n"
ENTRY = '''    "first_item_or_zero": Target(
        id="first_item_or_zero", description="First element or zero.", baseline_file="baselines/first_item_or_zero.py",
        function="first_item_or_zero", output="int", reference=lambda values: values[0] if values else 0, fixtures=_fixtures(),
        policy=_policy({"first_item_or_zero", "values", "result", "value", "list", "int"}, {"list"}, {("result", "append")}),
        hints=("return the first element without building a list", "keep the empty-input result",)),
'''


def targets_source():
    return (ROOT / "aether_lab/targets.py").read_text(encoding="utf-8")


def with_entry(source, entry=ENTRY):
    marker = "\n}\n\n\ndef get("
    assert marker in source
    return source.replace(marker, "\n" + entry.rstrip("\n").rstrip(",") + ",\n}\n\n\ndef get(", 1)


def proposal(**changes):
    base = {"schema": proposals.SCHEMA, "id": "add-first-item", "title": "Add a first-item target",
            "rationale": "Ledger shows saturation of the existing targets.", "evidence": ["48955853364"],
            "hypothesis": {key: f"{key} text" for key in proposals.HYPOTHESIS_KEYS},
            "changes": [
                {"path": "aether_lab/baselines/first_item_or_zero.py", "op": "add", "content": BASELINE},
                {"path": "aether_lab/baselines/first_item_or_zero_fast.py", "op": "add", "content": FAST},
                {"path": "aether_lab/targets.py", "op": "modify", "content": with_entry(targets_source())},
            ]}
    base.update(changes)
    return base


def problems(value):
    return proposals.validate_proposal(value, ROOT)


class SolvabilityTests(unittest.TestCase):
    def test_a_target_without_a_fast_solution_is_refused(self):
        import tempfile

        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch) / "repo"
            import shutil
            shutil.copytree(ROOT, copy, ignore=proposals.IGNORE)
            value = proposal()
            value["changes"] = [c for c in value["changes"] if not c["path"].endswith("_fast.py")]
            proposals.apply_proposal(value, copy)
            report = proposals.solvability_problems(_registry_of(copy), copy)
            self.assertTrue(any("no baselines/first_item_or_zero_fast.py" in item for item in report), report)

    def test_a_fast_solution_that_the_policy_forbids_is_refused(self):
        import tempfile, shutil

        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch) / "repo"
            shutil.copytree(ROOT, copy, ignore=proposals.IGNORE)
            value = proposal()
            for change in value["changes"]:
                if change["path"].endswith("_fast.py"):
                    change["content"] = BASELINE.replace("result.append(value)", "result.append(value)\n    result.sort()")
            proposals.apply_proposal(value, copy)
            report = proposals.solvability_problems(_registry_of(copy), copy)
            self.assertTrue(any("fast solution" in item for item in report), report)


def _registry_of(copy):
    import importlib.util
    spec = importlib.util.spec_from_file_location("targets_copy", copy / "aether_lab/targets.py", submodule_search_locations=None)
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["targets_copy"] = module
    spec.loader.exec_module(module)
    return module.REGISTRY


class StaticRuleTests(unittest.TestCase):
    def test_a_well_formed_target_proposal_passes_the_static_rules(self):
        self.assertEqual(problems(proposal()), [])

    def test_schema_id_text_and_evidence_are_checked(self):
        for override in ({"schema": "x"}, {"id": "Bad Id"}, {"id": "../x"}, {"title": ""}, {"title": "t" * 200},
                         {"rationale": 5}, {"evidence": []}, {"evidence": ["abc"]}, {"evidence": ["1"] * 11},
                         {"hypothesis": None}, {"hypothesis": {"claim": "x"}},
                         {"hypothesis": {key: "" for key in proposals.HYPOTHESIS_KEYS}},
                         {"hypothesis": {key: "x" * 241 for key in proposals.HYPOTHESIS_KEYS}}):
            self.assertTrue(problems(proposal(**override)), override)
        self.assertTrue(problems([]))

    def test_only_allowlisted_paths_and_operations_are_accepted(self):
        for path, op in ((".github/workflows/lab-session-worker.yml", "modify"), ("aether_lab/control.py", "modify"),
                         ("aether_lab/isolation.py", "modify"), ("aether_lab/benchmark.py", "modify"),
                         ("aether_lab/ledger.py", "modify"), ("aether_lab/agent.py", "modify"), ("docs/ROADMAP.md", "modify"),
                         ("aether/config/settings.yaml", "modify"), ("../outside.py", "add"), ("/etc/passwd", "add"),
                         ("aether_lab/baselines/../control.py", "add"), ("aether_lab/evil.py", "add"),
                         ("tests/aether_lab/test_x.txt", "add"), ("aether_lab/targets.py", "add"), ("package.json", "modify"),
                         ("aether_lab\\x.py", "add")):
            result = problems(proposal(changes=[{"path": path, "op": op, "content": "x = 1\n"}]))
            self.assertTrue(result, (path, op))

    def test_size_count_binary_and_duplicates_are_limited(self):
        big = {"path": "docs/proposals/big.md", "op": "add", "content": "x" * (proposals.MAX_FILE_BYTES + 1)}
        self.assertTrue(problems(proposal(changes=[big])))
        many = [{"path": f"docs/proposals/n{i}.md", "op": "add", "content": "x"} for i in range(proposals.MAX_FILES + 1)]
        self.assertTrue(problems(proposal(changes=many)))
        twice = [{"path": "docs/proposals/same.md", "op": "add", "content": "x"}] * 2
        self.assertTrue(any("twice" in item for item in problems(proposal(changes=twice))))
        self.assertTrue(problems(proposal(changes=[{"path": "docs/proposals/nul.md", "op": "add", "content": "a\x00b"}])))
        self.assertTrue(problems(proposal(changes=[{"path": "docs/proposals/x.md", "op": "add", "content": "x", "extra": 1}])))

    def test_secrets_and_dangerous_python_are_refused(self):
        key = "AIza" + "A" * 30
        self.assertTrue(problems(proposal(changes=[{"path": "docs/proposals/k.md", "op": "add", "content": key}])))
        self.assertTrue(problems(proposal(rationale=f"see {key}")))
        for code in ("import subprocess\n", "import os, socket\n", "from urllib import request\n", "eval('1')\n", "def broken(:\n"):
            result = problems(proposal(changes=[{"path": "tests/aether_lab/test_danger.py", "op": "add", "content": code}]))
            self.assertTrue(result, code)

    def test_existing_files_cannot_be_overwritten_by_add(self):
        existing = {"path": "tests/aether_lab/test_ledger.py", "op": "add", "content": "x = 1\n"}
        self.assertTrue(any("already exists" in item for item in problems(proposal(changes=[existing]))))


class TargetsChangeTests(unittest.TestCase):
    def check(self, new):
        return proposals.check_targets_change(targets_source(), new)

    def test_adding_a_target_is_the_only_allowed_change(self):
        self.assertEqual(self.check(with_entry(targets_source())), [])

    def test_unchanged_file_or_removed_or_edited_targets_are_refused(self):
        self.assertTrue(any("no new target" in item for item in self.check(targets_source())))
        edited = with_entry(targets_source()).replace('"Sorted unique integers."', '"Changed."')
        self.assertTrue(any("unique_sorted" in item for item in self.check(edited)))
        removed = with_entry(targets_source()).replace('"dedupe_stable": Target(', '"dedupe_stable_gone": Target(')
        self.assertTrue(any("dedupe_stable" in item for item in self.check(removed)))

    def test_changes_outside_the_registry_are_refused(self):
        sneaky = with_entry(targets_source()).replace("BUILTINS = {", "BUILTINS = {'open': open, ", 1)
        self.assertTrue(any("outside the REGISTRY" in item for item in self.check(sneaky)))
        extra_function = with_entry(targets_source()) + "\n\ndef helper():\n    return 1\n"
        self.assertTrue(any("outside the REGISTRY" in item for item in self.check(extra_function)))
        self.assertTrue(self.check("REGISTRY = 1\n"))
        self.assertTrue(self.check("def broken(:\n"))

    def test_too_many_new_targets_are_refused(self):
        entry = ENTRY
        more = with_entry(with_entry(with_entry(targets_source(), entry), entry.replace("first_item_or_zero", "second_one")),
                          entry.replace("first_item_or_zero", "third_one"))
        self.assertTrue(any("more than" in item for item in self.check(more)))


class DynamicCheckTests(unittest.TestCase):
    def test_a_good_proposal_is_accepted_after_the_clean_copy_passes_everything(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "proposal.json")
            path.write_text(json.dumps(proposal()))
            result = proposals.verify(path, ROOT)
        self.assertTrue(result["accepted"], result)
        self.assertIn("first_item_or_zero", result["dynamic"]["registry"]["targets"])
        self.assertTrue(result["dynamic"]["tests"]["passed"])
        self.assertFalse((ROOT / "aether_lab/baselines/first_item_or_zero.py").exists())  # the real repository is untouched

    def test_a_wrong_baseline_or_a_widened_policy_is_rejected(self):
        wrong = BASELINE.replace("return result[0]", "return result[-1]")
        wide = ENTRY.replace('{"list"}', '{"list", "sorted", "len", "int", "print"}')
        for changes in ([{"path": "aether_lab/baselines/first_item_or_zero.py", "op": "add", "content": wrong},
                         {"path": "aether_lab/targets.py", "op": "modify", "content": with_entry(targets_source())}],
                        [{"path": "aether_lab/baselines/first_item_or_zero.py", "op": "add", "content": BASELINE},
                         {"path": "aether_lab/targets.py", "op": "modify", "content": with_entry(targets_source(), wide)}]):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory, "proposal.json")
                path.write_text(json.dumps(proposal(changes=changes)))
                result = proposals.verify(path, ROOT)
            self.assertFalse(result["accepted"], result)
            self.assertTrue(result["dynamic"]["registry"]["problems"])

    def test_a_failing_added_test_blocks_the_proposal(self):
        failing = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_fails(self):\n        self.assertEqual(1, 2)\n"
        changes = proposal()["changes"] + [{"path": "tests/aether_lab/test_added.py", "op": "add", "content": failing}]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "proposal.json")
            path.write_text(json.dumps(proposal(changes=changes)))
            result = proposals.verify(path, ROOT)
        self.assertFalse(result["accepted"])
        self.assertFalse(result["dynamic"]["tests"]["passed"])

    def test_unreadable_or_invalid_files_are_rejected_without_running_anything(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "proposal.json")
            self.assertFalse(proposals.verify(path, ROOT)["accepted"])
            path.write_text("not json")
            self.assertFalse(proposals.verify(path, ROOT)["accepted"])
            path.write_text(json.dumps(proposal(id="X")))
            result = proposals.verify(path, ROOT)
            self.assertFalse(result["accepted"])
            self.assertNotIn("dynamic", result)

    def test_dynamic_check_runs_with_no_credentials_in_its_environment(self):
        env = proposals._child_env()
        self.assertFalse([name for name in env if re.search(r"KEY|TOKEN|SECRET|GEMINI", name.upper())])


WORKFLOW = (ROOT / ".github/workflows/lab-proposal.yml").read_text(encoding="utf-8")


def step(name):
    start = WORKFLOW.index(f"- name: {name}")
    nxt = WORKFLOW.find("\n      - name:", start + 1)
    return WORKFLOW[start:nxt if nxt != -1 else len(WORKFLOW)]


class WorkflowTests(unittest.TestCase):
    def test_verification_runs_before_any_credential_is_used_and_has_none(self):
        verify = step("Verify the proposal independently (no credentials in this step)")
        self.assertNotIn("GH_TOKEN", verify)
        self.assertNotIn("github.token", verify)
        self.assertLess(WORKFLOW.index("Verify the proposal"), WORKFLOW.index("x-access-token"))
        self.assertIn("persist-credentials: false", WORKFLOW)

    def test_it_never_merges_and_only_stages_allowed_directories(self):
        self.assertNotRegex(WORKFLOW, r"gh pr merge|--auto|git merge|push.*\bmain\b")
        self.assertIn("git add -A -- aether_lab tests/aether_lab docs/proposals", WORKFLOW)
        self.assertIn("lab-proposal/", WORKFLOW)

    def test_staging_survives_an_absent_proposals_directory(self):
        create = step("Create the proposal branch and open a pull request (never merged here)")
        self.assertIn("mkdir -p docs/proposals", create)
        self.assertLess(create.index("mkdir -p docs/proposals"), create.index("git add -A --"))

    def test_only_a_worker_run_on_main_is_accepted_and_actions_are_pinned(self):
        self.assertIn(".github/workflows/lab-session-worker.yml main workflow_dispatch", WORKFLOW)
        for line in WORKFLOW.splitlines():
            if "uses:" in line:
                self.assertRegex(line, r"@[0-9a-f]{40}\b")
        self.assertNotRegex(WORKFLOW, r"(?m)^\s*(run:\s*)?sleep\b")


if __name__ == "__main__":
    unittest.main()
