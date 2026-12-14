# Changelog entries 4.69 to 4.70 (moved from CHANGELOG.md, text unchanged)

## 4.70 — Lab: the drafting step runs the verifier's registry check before writing a proposal

- A1 observation: at 42 entries (worker `48992712047`) the third model form passed drafting (`running_maximum`), and the independent verifier (`lab-proposal.yml` run `48992926787`) refused it: "running_maximum: baseline failed (ValueError)" (a name outside the policy at run time) and the lab tests failed in the copy; no PR was opened. The refusal came too late to reach the model.
- `propose.precheck`: after the static checks, drafting runs `aether_lab.proposals registry-report` on a throw-away copy (no credentials, as the verifier does); its problems are a refusal that the retry loop of 4.69 returns to the model. The verifier is unchanged and still decides; `registry_report` now adds the exception message to "baseline failed". Test changed: the wrong-baseline test builds the proposal with `check=False` to show the verifier catches it, and asserts that drafting now refuses it too.

## 4.69 — Lab: a refused proposal form is sent back with the reason

- A1 observation: session `48988972753` (dispatch) ran 6 experiments; the drafting step reached its first proposal turn at 36 entries (worker `48989774545`), Gemini filled the form, and the validator refused it ("reference attributes: only dict.fromkeys"); no PR. Ledger now 39 entries.
- `aether_lab/propose.generate`: up to `DRAFT_ATTEMPTS` = 3 model calls per turn; after a refusal the same prompt is sent again with the validator's reason. The validator, the verifier, the turn rule and one open PR are unchanged. New test `test_a_refused_form_is_sent_back_with_the_reason_at_most_three_times`.
