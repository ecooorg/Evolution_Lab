import ast
import json
import os
import tempfile
import unittest
from pathlib import Path

from aether_lab import propose, proposals, targets

if os.environ.get(proposals.NESTED):
    raise unittest.SkipTest("running inside a verification copy: the proposal is already applied there")

ROOT = Path(__file__).resolve().parents[2]
FORM = {
    "id": "sorted_distinct", "description": "Sorted distinct integers, written the slow way.", "output": "list",
    "reference": "sorted(set(values))",
    "baseline": ("def sorted_distinct(values: list[int]) -> list[int]:\n    result: list[int] = []\n    for value in values:\n"
                 "        if value not in result:\n            result.append(value)\n    result.sort()\n    return result\n"),
    "fast": "def sorted_distinct(values: list[int]) -> list[int]:\n    return sorted(set(values))\n",
    "names": ["sorted_distinct", "values", "result", "value", "sorted", "set", "list", "int"], "calls": ["sorted", "set", "list"],
    "methods": ["result.append", "result.sort"],
    "hints": ["build a set and sort once", "avoid the membership test on a list", "keep exact results on empty input"],
}


def summary(entries=24, **stats):
    full = {t: {"accepted": 4, "best_speedup_min": 30.0} for t in targets.ids()}
    full.update(stats)
    return {"entries": entries, "by_target": full}


def ask_with(form):
    return lambda _prompt: "```json\n" + json.dumps(form) + "\n```"


class ReadinessTests(unittest.TestCase):
    def test_it_proposes_only_on_a_turn_and_only_when_targets_are_saturated(self):
        self.assertTrue(propose.ready(summary())[0])
        self.assertFalse(propose.ready(summary(entries=26))[0])
        self.assertFalse(propose.ready(summary(entries=0))[0])
        weak = {t: {"accepted": 0, "best_speedup_min": None} for t in targets.ids()}
        self.assertFalse(propose.ready(summary(**weak))[0])
        self.assertFalse(propose.ready({})[0])
        self.assertFalse(propose.ready({"entries": "12"})[0])

    def test_proposal_turn_every_six_entries(self):
        self.assertEqual(propose.PROPOSE_EVERY, 6)
        self.assertTrue(propose.ready(summary(entries=36))[0])
        self.assertTrue(propose.ready(summary(entries=42))[0])
        self.assertTrue(propose.ready(summary(entries=37))[0])  # the summary may lag by one entry
        self.assertFalse(propose.ready(summary(entries=33))[0])
        self.assertFalse(propose.ready(summary(entries=38))[0])
        self.assertFalse(propose.ready(summary(entries=3))[0])


class DraftTests(unittest.TestCase):
    def draft(self, **changes):
        return propose.draft_entry({**FORM, **changes})

    def test_a_good_form_becomes_a_registry_entry(self):
        draft = self.draft()
        self.assertEqual(draft["id"], "sorted_distinct")
        self.assertIn("reference=lambda values: sorted(set(values))", draft["entry"])

    def test_membership_and_range_are_allowed_in_a_reference(self):
        draft = self.draft(reference="[v for v in values if v in range(0, 1000)]")
        self.assertIn("range(0, 1000)", draft["entry"])
        self.draft(reference="[v for v in values if values.count(v) > 1]")
        self.draft(reference="next((v for v in values if values.count(v) > 1), 0)", output="int")
        for bad in ("[values.index(1000)]", "[v for v in values if values.pop()]", "set(values).union(values)", "values.__len__()"):
            with self.assertRaises(propose.ProposalDraftError, msg=bad):
                self.draft(reference=bad)

    def test_annotation_builtins_used_by_the_baseline_join_the_policy(self):
        names = [n for n in FORM["names"] if n not in ("list", "int")]
        draft = self.draft(names=names)
        policy_names = ast.literal_eval(draft["entry"].split("policy=_policy(", 1)[1].split("}, {", 1)[0] + "}")
        self.assertTrue({"list", "int"} <= policy_names, policy_names)

    def test_bad_forms_are_refused(self):
        bad = [{"id": "unique_sorted"}, {"id": "Bad-Id"}, {"id": "x"}, {"output": "dict"}, {"description": "x\ny" * 3},
               {"reference": "open('x')"}, {"reference": "values.__class__"}, {"reference": "len(values) ** 9"},
               {"reference": "sum(values) * 100000"}, {"reference": "__import__('os')"}, {"reference": "values["},
               {"reference": "len(values)", "output": "list"}, {"reference": "sorted(values)", "output": "int"},
               {"baseline": "def other(values):\n    return 1\n"}, {"baseline": FORM["baseline"].replace("not in", "in").replace("if value in result", "if value + 1 in result")},
               {"baseline": FORM["baseline"].replace("return result", "return other")}, {"baseline": FORM["baseline"] + "x = 1\n"},
               {"baseline": "def sorted_distinct(values:\n"}, {"baseline": "x\n" * 30}, {"names": ["a"]},
               {"names": ["__class__", "values"]}, {"calls": ["open"]}, {"methods": ["result.pop"]}, {"methods": ["os.system"]},
               {"hints": ["a"]}, {"hints": ["x" * 200] * 3}]
        for change in bad:
            with self.assertRaises(propose.ProposalDraftError, msg=str(change)[:60]):
                self.draft(**change)
        with self.assertRaises(propose.ProposalDraftError):
            propose.draft_entry({**FORM, "extra": 1})

    def test_insertion_keeps_the_rest_of_the_module_unchanged(self):
        source = (ROOT / "aether_lab/targets.py").read_text(encoding="utf-8")
        new = propose.insert_entry(source, self.draft()["entry"])
        self.assertEqual(proposals.check_targets_change(source, new), [])


class ProposalTests(unittest.TestCase):
    def test_the_generated_proposal_passes_the_independent_verifier(self):
        proposal, reason = propose.generate(summary(), "48955853364", ROOT, ask_with(FORM))
        self.assertIsNotNone(proposal, reason)
        self.assertEqual(proposal["id"], "add-sorted-distinct")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "proposal.json")
            path.write_text(json.dumps(proposal))
            result = proposals.verify(path, ROOT)
        self.assertTrue(result["accepted"], result)
        self.assertIn("sorted_distinct", result["dynamic"]["registry"]["targets"])

    def test_a_wrong_baseline_is_caught_by_the_verifier_not_by_trust(self):
        form = {**FORM, "baseline": FORM["baseline"].replace("result.sort()\n    ", "")}
        proposal = propose.make_proposal(ask_with(form)(""), summary(), "1", ROOT, check=False)
        self.assertIsNotNone(proposal)
        refused, reason = propose.generate(summary(), "1", ROOT, ask_with(form))  # the drafting precheck also catches it
        self.assertIsNone(refused)
        self.assertIn("baseline differs", reason)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "proposal.json")
            path.write_text(json.dumps(proposal))
            result = proposals.verify(path, ROOT)
        self.assertFalse(result["accepted"])
        self.assertTrue(any("baseline differs" in item for item in result["dynamic"]["registry"]["problems"]))

    def test_every_failure_is_a_reason_not_an_exception(self):
        self.assertIsNone(propose.generate(summary(entries=8), "1", ROOT, ask_with(FORM))[0])
        for text in ("not json", "[]", "{}", "```json\n{}\n```"):
            proposal, reason = propose.generate(summary(), "1", ROOT, lambda _p, t=text: t)
            self.assertIsNone(proposal)
            self.assertIn("draft refused", reason)

        def boom(_prompt):
            raise TimeoutError("network")

        proposal, reason = propose.generate(summary(), "1", ROOT, boom)
        self.assertIsNone(proposal)
        self.assertIn("TimeoutError", reason)

    def test_a_refused_form_is_sent_back_with_the_reason_at_most_three_times(self):
        bad = "```json\n" + json.dumps({**FORM, "reference": "values.copy()"}) + "\n```"
        prompts = []

        def ask(answers):
            def call(prompt):
                prompts.append(prompt)
                return answers[len(prompts) - 1]
            return call

        proposal, reason = propose.generate(summary(), "1", ROOT, ask([bad, ask_with(FORM)("")]))
        self.assertIsNotNone(proposal, reason)
        self.assertIn("attempt 2", reason)
        self.assertIn("only dict.fromkeys", prompts[1])
        prompts.clear()
        proposal, reason = propose.generate(summary(), "1", ROOT, ask([bad] * 5))
        self.assertIsNone(proposal)
        self.assertEqual(len(prompts), propose.DRAFT_ATTEMPTS)
        self.assertIn("draft refused", reason)

    def test_the_prompt_names_the_contract_and_carries_no_secrets(self):
        prompt = propose.build_prompt(summary())
        for word in ("ONE new research target", "exactly these keys", "dedupe_stable", "unique_sorted"):
            self.assertIn(word, prompt)
        self.assertNotIn("AIza", prompt)

    def test_command_line_writes_the_decision_and_no_proposal_when_not_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "summary.json").write_text(json.dumps(summary(entries=5)))
            self.assertEqual(propose.main(["--ledger-summary", str(root / "summary.json"), "--output-dir", str(root / "out"), "--repo", str(ROOT)]), 0)
            self.assertFalse((root / "out" / "proposal.json").exists())
            self.assertFalse(json.loads((root / "out" / "proposal-decision.json").read_text())["written"])


if __name__ == "__main__":
    unittest.main()


WORKER = (ROOT / ".github/workflows/lab-session-worker.yml").read_text(encoding="utf-8")
PROPOSAL = (ROOT / ".github/workflows/lab-proposal.yml").read_text(encoding="utf-8")


def step(text, name):
    start = text.index(f"- name: {name}")
    end = text.find("\n      - name:", start + 1)
    return text[start:end if end != -1 else len(text)]


class WiringTests(unittest.TestCase):
    def test_the_drafting_step_has_model_keys_but_no_github_token_and_never_fails_the_run(self):
        draft = step(WORKER, "Draft a proposal for a new research target when the existing ones are saturated (no GitHub token)")
        self.assertIn("GEMINI_API_KEY", draft)
        self.assertNotIn("GH_TOKEN", draft)
        self.assertNotIn("github.token", draft)
        self.assertIn("continue-on-error: true", draft)
        self.assertIn("python -m aether_lab.propose", draft)

    def test_drafting_runs_before_the_artifact_is_uploaded_and_dispatch_comes_after(self):
        self.assertLess(WORKER.index("Draft a proposal"), WORKER.index("Upload cycle evidence"))
        self.assertLess(WORKER.index("Upload cycle evidence"), WORKER.index("gh workflow run lab-proposal.yml"))
        dispatch = step(WORKER, "Ask the trusted proposal workflow to verify a drafted proposal (it opens a pull request only if it passes)")
        self.assertIn("steps.upload.outcome == 'success'", dispatch)
        self.assertIn("hashFiles('aether-lab-output/proposal.json') != ''", dispatch)
        self.assertIn("continue-on-error: true", dispatch)

    def test_only_one_proposal_may_be_open_and_it_is_checked_before_any_download(self):
        self.assertIn("lab-proposal/", step(PROPOSAL, "Allow only one open lab proposal at a time"))
        self.assertLess(PROPOSAL.index("Allow only one open lab proposal"), PROPOSAL.index("Download the worker artifact"))
        self.assertIn("steps.single.outputs.open != 'true'", step(PROPOSAL, "Download the worker artifact (data only)"))


class HypothesisTests(unittest.TestCase):
    def test_every_generated_proposal_states_control_metric_refutation_and_stop(self):
        from aether_lab import proposals as proposals_module

        stated = propose.hypothesis("first_repeat")
        self.assertEqual(tuple(stated), proposals_module.HYPOTHESIS_KEYS)
        self.assertTrue(all(0 < len(text) <= 240 for text in stated.values()))
        self.assertIn("1.10", stated["metric"])
