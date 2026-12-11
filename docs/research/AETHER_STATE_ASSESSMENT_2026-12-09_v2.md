# Reassessment of Aether / Reverse State (Report v2)

| Field | Value |
|---|---|
| Assessment date | 2026-12-09 |
| Repository | `ecooorg/reverse`, branch `main`, version **3.1.12** (HEAD `f735f9e`, latest owner commit `d708522`) |
| Previous report | `AETHER_STATE_ASSESSMENT_2026-12-09.md` (version 3.1.11) |
| Work type | Read-only analysis in a sandbox; no repository files were changed |

## Summary

All six previous findings have been addressed: three fully, two substantially with minor residuals, and one partially. One substantive architectural question remains (a workflow modifies a protected settings file), along with unfinished ledger-growth work and low test coverage for modules intended for evolution. I found no new defects that break the build, tests or security.

## What was checked

| Check | Result |
|---|---|
| Python tests (`tests/aether`, `tests/reverse`) | 309 passed in 6 s; hashes of `aether/memory` and `aether/state` were unchanged after the run |
| Node tests | 193 passed |
| Node capability suite | 192 passed, 0 errors |
| Build, structure, format, size, lint, static analysis, MCP documentation | all green (360 structure files, 143 format files, 93 files and 20,007 lines in `src/`) |
| Secrets in repository | none found |
| Workflow actions | all pinned by SHA (0 unpinned) |
| Data | graph and database read from an untouched copy of `main` |

Not checked: Actions run history and exact SHA 3.1.12 in CI, private `reverse-evolution-test`, live pulse and Gemini behavior, Docker sandbox build, mutation tests.

## Status of previous findings

| # | Finding | Status | Evidence |
|---|---|---|---|
| 1 | Tests write to production state | **fixed** | `conftest.py` redirects the database, graph and state to a temporary directory and verifies hashes at session end; `aether_ci.yml` and `aether_measure.yml` include `git diff --exit-code -- aether/memory aether/state` |
| 2 | Indexer builds an incomplete graph | **substantially fixed** | Graph: 239 nodes (93 modules, 37 tests, 31 CLI commands, **78 MCP tools**, matching `docs/MCP.md`), 555 edges (358 `imports`, **88 `tested_by`**, 109 `exposes`); `first_seen`/`last_verified`/`updated_at` are populated. See N3 and N4 for residuals |
| 3 | Ledger growth | **partial** | Push runs no longer write state (all write steps are under `event_name != 'push'`); reflections are deduplicated (45 unique, none are JSON reports); telemetry moved to `telemetry_reports`; a daily-summary table exists. Growth remains; see N2 |
| 4 | Work sequencing got ahead of documentation | **fixed** | `docs/AETHER_TRACE_DECISIONS.md` retrospectively records T0-02…T0-04 and explains that `trace_origin` column and `provenance` field are different entities. T0-05 is honestly marked open |
| 5 | Documentation drift | **substantially fixed** | README and `EXECUTION_STATE.md` now link to `ROADMAP.md`; “consciousness” notes moved to `docs/research/` with a “non-normative” label; `aether_test.md` was removed. See N7 for residuals |
| 6 | Digest reads a private repository | **fixed** | No references to `reverse-evolution-test` remain in `aether_six_hourly_digest.yml` |

Previously closed items were reconfirmed: `host_class` (all 561 observations have class `gh-linux-x64-ubuntu26-20261129.15.1`), sleep-step ordering (acceptance check after persistence), and a unified path policy for the rollback script.

## New findings

### N1. Workflow modifies a protected settings file (architecture, medium priority)

The “Apply G5 activation or legacy rollback after scheduled soak” step in `aether_sleep.yml` calls `apply_g5_activation` on schedule; it edits `aether/config/settings.yaml` (key `grounding.codelets`: shadow ↔ active) and commits the change to `main` as `github-actions[bot]`. `aether/config/` is in `protected_paths`, and TRACE specification rule R1 prohibits the Aether identity from changing the ring except for `aether/state/**` and `aether/memory/**`. The switch itself is narrow (one line via regular expression, conditions: schedule, owner authorization, full soak, automatic rollback to `legacy`; three tests), but `codelets_owner_authorized: true` is stored in the same file that is modified.

**Action.** Option A (preferred): move the mode and authorization flag to `aether/state/g5_codelet_activation.json` (the ledger already exists there), leaving `settings.yaml` as the default. Option B: keep the current design but document the exception in `AGENTS.md`, add a test that exactly one line changes, and reference the owner's message instead of a Boolean flag.

### N2. The ledger still grows too quickly (medium priority)

Across two database snapshots, the database grew from 1.19 MiB to 1.93 MiB in about six hours (GROUND target: no more than 1 MiB per week, 8 MiB ceiling). There are 561 observations (374 for December 8 and 187 for December 9 at the time of inspection), 1,794 evidence records and 468 measurement runs.

Causes:
- **Manual acceptance runs.** Each sleep `workflow_dispatch` creates three bot commits (consolidation, soak finalization, state persistence), and owner commits trigger another run.
- **Stale indexer evidence.** Of 1,794 `evidence` rows, 580 belong to `indexer@2` and 794 to `indexer@3`. Rows from earlier indexer versions remain forever after a version change.
- **Text-based index.** The unique index `idx_reflections_outcome_content` occupies about 176 KiB while the reflections table itself is about 64 KiB.
- **Telemetry.** `telemetry_reports` has 104 records (about 147 KiB); G3/G5/G6/G7 records are not pruned.

**Action.** Mark and delete evidence from previous indexer versions once replaced; store a content hash instead of indexing the full text in the reflections table; prune telemetry (latest N records per type plus daily summaries); do not perform full state writes for `workflow_dispatch` acceptance runs (the isolated `aether_accelerated_acceptance.yml` already exists for this); add a CI database/graph size check that fails above the threshold.

### N3. Low test coverage for modules intended for evolution (medium priority)

A direct `tested_by` relationship exists for 50 of 93 modules and only 10 of the 26 modules eligible under the evolution list (`analysis-*`, `benchmark-*`, `providers-*`). Examples of modules without a direct relationship include `analysis-android`, `analysis-binary-parse`, `analysis-dotnet`, `analysis-javascript`, `analysis-wasm` and `benchmark-environment`. Some are covered indirectly (through CLI, MCP and the capability suite), but the indexer does not see that. The plan requires `allowlist_mastery ≥ 0.90` for level A3; the current actual estimate is about 0.38.

**Action.** Track transitive coverage (test → CLI/MCP tool → module) as a separate relationship, such as `exercised_by`, with less weight than direct `tested_by`. For modules without direct tests, decide whether new tests are needed or whether those modules are unsuitable for evolution.

### N4. Homogeneous graph values (low priority, expected at the current stage)

All 555 edges have confidence 0.8, all 239 nodes have `sti = 0.0`, live drives `reverse_mastery` and `allowlist_mastery` are 0.0, and “curiosity” stays around 0.98. The scheduler receives constants; only recency differentiates them. This is expected while G3 and G5 operate in shadow mode, but differentiation is required before activation.

**Action.** Calculate `sti` deterministically (for example, using centrality and freshness); before activation, do not assign nonzero priority-formula weight to these members when they have no variance; increase confidence through measurements (E2 and above), not E1 alone.

### N5. Chaotic forward fixes on `main` (process, medium priority)

From 08:05 to 08:16 UTC, about 10 consecutive owner commits were pushed to `main` to fix one area: “Pass repository root to planner SHA resolver”, two instances of “Allow planner SHA test double to accept repository root”, “fix(aether): planner SHA and sleep acceptance dispatch”, followed by “Plan source inventory at unique directories…”, “Use directory-scoped target…”, “Test directory-scoped G5 source inventory planning”, “Align planner test…” and “fix(aether): source inventory and sleep acceptance dispatch”. These are Python tests that run in 6 seconds; each failed attempt cost a red Actions run and bot commits.

**Action.** Before pushing, run `pytest -q tests/aether tests/reverse` and `node tests/check-structure.mjs` in the assistant sandbox. Add `scripts/preflight.sh` (format, structure, Python tests, size) and reference it in `AGENTS.md`. After the first failed fix, return to the last green SHA, as required by AGENTS.

### N6. Minor code and quality defects (low priority)

- In `aether/core/git_sync.py` (publishing an evolution commit), the result of `fetch` is assigned to a variable but not checked; on failure, `FETCH_HEAD` may point to stale state and lead to an incorrect “ancestor” conclusion. This path is disabled along with evolution, but it is protective and should be fixed before T3: check `returncode`.
- `pyflakes` finds about 20 issues: unused imports and variables in `aether/bridge/accelerated_acceptance.py`, `controlled.py`, `sleep_engine.py` (two redundant `with connect() as db` blocks) and `tests/aether/test_*.py`. **Action:** add `pyflakes` or `ruff` to Aether CI.
- Python dependencies are specified as ranges (`google-genai>=1.0,<2`, `pytest>=8,<10`); `pytest` is in the main requirements file and there is no fixed lockfile. **Action:** split `requirements.txt` and `requirements-dev.txt`, and pin versions (or use `pip-compile` with hashes) for reproducible builds.

### N7. Documentation residuals (low priority)

- `docs/AETHER_STATE_ASSESSMENT.md` and `docs/research/AETHER_STATE_ASSESSMENT.md` are identical (13,304 bytes): retain one copy.
- The *Status at a glance* block in `ROADMAP.md` consists of paragraphs of 1,500–2,400 characters, and the file has grown to 1,722 lines; status is difficult to find. **Action:** move phase status into a table and move evidence history into a separate file.
- `docs/skill-investigation.md` is a small skill note without a label; if it is non-normative, move it to `docs/research/`.

### N8. Incomplete verification

CHANGELOG 3.1.12 explicitly says that exact-SHA runs and T0-05 (runner execution cost) remain open. Until their run IDs are recorded, the findings are not formally closed. I checked the result locally but cannot see Actions.

**Action.** Record the run IDs of four workflows for the final SHA (`f735f9e` or a later one) in `ROADMAP.md` and close T0-05.

## Improvement proposals

1. **End-to-end launch readiness report.** Compute and publish ELG-1…ELG-9 gate status daily (even when most are “not completed”); this makes the calendar plan a visible metric.
2. **Evolution coverage index.** Show in `/coverage` the share of modules on the evolution list by level: direct test, transitive coverage, mutation score.
3. **Unified state-size control.** Set limits for `memory.db` and `knowledge_graph.json`, with a clear explanation of which tables grew.
4. **Separate owner authorization from the action.** Store a link to the owner's message (an identifier from the authenticated channel) instead of a flag, and verify that it exists before activation.
5. **Automatic run-ID recording.** After a green check on a SHA, append a row to the phase journal so phase closure does not depend on manual documentation edits.

## What is working well

- Fixes address root causes rather than symptoms: test isolation exists both in fixtures and CI; the indexer has live tests for MCP tool count and `tested_by`; T0 decisions are recorded with an explicit retrospective label.
- CHANGELOG honestly lists what remains open.
- Calendar gates are not bypassed: push runs do not count as nights, and G5 activation requires a schedule and a full soak.
- Version and verification discipline is maintained at a high pace: 309 Python tests, 193 Node tests and 192 capability-suite checks pass.

## Recommended order

1. N1: decide where G5 mode should live (recommend `aether/state`) before activation occurs.
2. N2 and N8: limit ledger growth and record run IDs for 3.1.12.
3. N3: determine which evolution-list modules are genuinely ready for A3 and add transitive coverage.
4. N5 and N6: preflight script, pyflakes in CI, dependency pinning and a `fetch` result check in `git_sync.py`.
5. N7 and N4: documentation cleanup and graph-value differentiation before G3/G5 activation.
