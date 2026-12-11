# NEXT.md section "Attempt log 54–64" as it stood in 4.35 (frozen copy)

Added in 4.36 when NEXT.md was condensed; never edited or deleted.

## Attempt log 54–64 (4.7–4.16; condensed in 4.22)

Per-attempt notes are in `archive/NEXT_pre_4.22_arch.md`; live counts are in `aether/state/test_evolution_trial.json`. Outcomes:
- 54/55: shared `aether-cognitive-lock` cancelled measurement runs (WF-01); fixed by the `route` job and a job-level lock (4.8–4.9).
- 56: green baseline refused because `format_check` was missing from the completeness set (4.9). 57: a test wrote an executable into noexec `/tmp` (4.10). 60: result line exceeded the sandbox output cap (4.13). 61: capability fixtures exceeded `ulimit -n 1024` (4.14).
- 58, 62, 64: legitimate T2-03 admission rejections. 59: first full isolated cycle; candidate regressed Capabilities on the remote check (4.12 added the capability suite to the sandbox). 63: candidate failed the sandbox `capability_check`.
- Shadow algorithms added: CG-09 E4 producer (4.10), EV-01/02 admission forecast (4.15; matched the gate 2 of 2). 4.21: the evidence commit keeps `memory.db` only every 10th attempt; verified on the first later attempt (state-only commit).
- 4.22.0: ROADMAP and NEXT condensed; old text in `archive/docs/ROADMAP_pre_4.22_arch.md` and `archive/NEXT_pre_4.22_arch.md`. The 4.21 evidence-commit rule was observed working: the first later attempt committed only `test_evolution_trial.json`.

