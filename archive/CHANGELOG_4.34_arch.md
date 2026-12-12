## 4.34 — Pre-screen never prefers a candidate that changed behaviour

- Attempt 82 (`48822586050`, base `55d7878`, 4.33.0, M-04) was `rolled_back` at candidate validation: all three pre-screen candidates removed the file SHA-256 hashing (operation count -99.9%, wall -97%), the E4 correctness digest rejected them, but the pre-screen still chose one by effect and the capability test "Binary result carries a SHA-256 evidence record" failed in the sandbox. Gates and tests worked as designed; main was not touched.
- `candidate_prescreen`: a candidate whose correctness fingerprint changed ranks last (`correctness_unchanged` in each row). The EV-04 context now tells the model not to drop or change evidence and to prefer fewer repeated reads or larger hash chunks.
- New test `test_attempt_82_candidate_that_changes_behaviour_is_never_preferred`; no test changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.
