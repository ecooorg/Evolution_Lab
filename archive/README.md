# Archive

Frozen original copies of documents that were condensed in 4.20, plus text removed in 4.19. **Do not read anything here unless a task needs the exact old wording** (for example an old audit finding, a closed patch plan or a stage-specification section named "full section: ..." in a condensed document). Do not edit, link from product documents other than as a pointer, or add new files except when you condense another document (copy the original first).

| File | What it is |
|---|---|
| `docs/*.md` | Pre-4.20 originals of the condensed documents under `docs/` (ROADMAP is the pre-4.19 original) |
| `NEXT.md`, `AGENTS.md`, `README.md` | Pre-4.20 originals of the root documents |
| `CHANGELOG_to_4.18.md` | Complete changelog up to 4.18 (releases before 4.0 included) |
| `research/`, `ROADMAP_STATUS_HISTORY.md`, `AETHER_STATE_ASSESSMENT.md`, `PRODUCT_AND_ITERATION_PLAN.md`, `ITERATION_READINESS.md` | Documents removed or reduced to pointers in 4.19 |

The archive is skipped by `tests/check-structure.mjs` (relative links in frozen originals are not maintained) and is not covered by `tests/aether/test_docs_budget.py`.
