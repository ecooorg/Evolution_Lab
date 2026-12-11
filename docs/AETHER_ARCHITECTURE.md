# Aether architecture

Aether is an optional Python 3.12 cognitive subsystem. Reverse remains a standalone TypeScript CLI/MCP product with no new npm runtime dependencies.

## Cognitive cycle

1. CoreMemory keeps persona, owner context and at most three active focus items.
2. Owner, homeostasis, Reverse anomaly and curiosity codelets compete using
   `0.45 urgency + 0.30 novelty + 0.25 drive alignment`.
3. Only the top three signals enter the Global Workspace.
4. SQLite stores episodes, reflections, issue conversations, evolution history and API budget.
5. The knowledge hypergraph stores nodes and multi-node edges with strength, confidence and STI.
6. Spreading activation propagates over two hops; high-confidence contradictions are surfaced, not silently overwritten.
7. The Critic simulates path and historical risks before any proposed change.

## Intrinsic motivation and Research Goals (approved, planned)

The R&A 3.0 design in [AETHER_MOTIVATION.md](AETHER_MOTIVATION.md) extends the existing cognitive cycle; it does not replace Codelets, Global Workspace, Homeostasis, Hypergraph, Memory, Sleep Engine or Critic. Planned work is assigned to GROUND G5–G7 and TRACE T0–T8.

The design retains the existing drives and adds evidence-grounded signals (knowledge gaps, information gain, noise-aware prediction error, novelty, goal relevance, actionability, cost and risk), an integral Growth assessment, a hierarchy of Owner/System/Development/Research Goals, and structured Reflexion lessons. The G5-10 foundation now exists in aether/core/motivation.py: it validates evidence provenance/freshness/noise, computes a provisional deterministic score and ranks candidates in shadow-only mode. This does not yet connect to the live pulse, execute research or authorize source changes; G5-11/12, G6-09 and G7-09 remain planned.

Research Goals are proposals by default. They do not authorize execution, alter the protected ring, or grant source-mutation permissions. The design explicitly permits `no_action` when no useful safe task exists. This is a functional autonomy objective, not a claim of subjective consciousness.

## Boundaries

All of `.github/workflows/`, `aether/core/`, `aether/llm/`, `aether/storage/`, `aether/comms/`, configuration and Aether tests are protected. Evolution is disabled by default. The current sleep cycle consolidates memory and indexes Reverse; it does not edit source code.


## Memory self-editing and sleep-time compute

When Gemini is configured, an owner-message turn may return a structured reply plus up to five memory actions. The action gate permits append to owner_context/active_focus and replacement only in owner_context; it rejects empty, oversized, malformed or disallowed actions. The CoreMemory size limit is checked before each write.

The nightly sleep cycle consolidates SQLite history, indexes Reverse source, checkpoints the WAL and may ask Gemini for a reflection. Reflections are archival records, not verified facts or authorization to change source code.


## Conscious hypothesis and Critic

The /experiment command can request a compact ConsciousHypothesis from the deep Gemini model: one target component, one intervention, an expected effect and explicit risks. The Critic checks the target against protected paths and the configured allowlist, then performs a static historical-risk simulation. An approved proposal is not an authorization to edit code; source evolution remains disabled until R-21 is closed.


## Isolated source evolution

The evolution module is implemented behind evolution_enabled=false. It requests a one-file diff for an allowlisted Reverse module, rejects protected or unsafe paths, applies it in a detached worktree, runs baseline/candidate npm and pytest gates, checks validation runtime, and uses a fast-forward-only direct-main push guarded by the inspected SHA. Failed post-push CI can trigger a normal revert commit. The pipeline has not yet been exercised with evolution enabled; R-21 remains open.


### G5-11 prediction ledger (3.1.6, shadow)

The planner now pre-registers an M-05 duration prediction before a measurement runs. Prediction uncertainty uses same-host/repository/code-fingerprint MAD after seven samples, otherwise the metric registry noise floor. The resolved prediction stores a bounded normalized error and evidence references. Novelty decays geometrically for repeated target/metric pairs. This does not alter the live pulse winner, authorize actions, or enable source evolution; exact-SHA verification is pending.


### G5-12 hierarchical goals (3.1.7, pending verification)

Goal records persist the Owner/System/Development/Research hierarchy. Research Goals remain proposals even after owner acceptance; execution authority is always a separate permission boundary. The goal registry cannot modify safety gates, budgets, allowlists or source-evolution permissions.


### G6-09 structured Reflexion (3.1.8, pending verification)

The Critic can consult structured, evidence-backed Reflexion lessons. Reuse is scoped to a component/metric, bounded by cause uncertainty and expiry, and blocked by open contradictions. Reflexion is advisory memory, not execution authority.


### G5/G6/G7 and TRACE safety foundations (3.1.15)

The G5 novelty/anomaly scorers use bounded inputs; G6 coverage/trust reporting separates measured, derived and hypothesis evidence and exposes PSI/A3 diagnostics without granting authority; G7 computes privacy-preserving storage growth trends. TRACE T1-11 is development readiness only. TRACE T2-02 writes immutable, hash-chained predictions and verifies the preregistration commit is a strict ancestor of a candidate. All these surfaces remain diagnostic/shadow-only; source evolution stays disabled.


## GROUND evidence and owner readiness checkpoint — 2026-12-10

- The iteration verifier and negative tests are implemented, but signed scenario acceptance remains blocked until the owner provisions the Ed25519 Actions secret/public-key variable pair.
- G3 accelerated graph evaluation passed 7/7 with zero invariant violations in runs `48490179256` and `48553814596`; registered signed/Critic-reviewed G3 scenario iterations remain open.
- G4 pinned-runner run `48553814596` passed all eight metric calibrations and the same-code no-change control; the earlier noisy run `48490179256` is superseded for the pinned-runner calibration. Threshold remains CV ≤ 0.10; long-term baselines and registered scenario evidence remain open.
- G5 remains shadow; G6 installed-PWA owner acceptance is PASS, while automated coverage/trust scenarios remain open; G7 has regression coverage and same-SHA sleep windows, but the nine signed scenario iterations remain open.
- Private chat Worker deployment `48511531099` and Pages deployment `48511531273` succeeded on `42ffbdbf7ba4bf399060b7907dc48a78306638a3`. Owner OAuth and private send/reply acceptance was explicitly confirmed PASS by the owner. The owner also reports that the Ed25519 signing secret and trusted public-key variable are configured; signed scenario artifacts and independent Critic runs remain open.
- `evolution_enabled=false`; no autonomy or candidate-execution authority is implied by this checkpoint.


### Gemini credential failover (3.1.47)

The direct Gemini client selects the primary `GEMINI_API_KEY` followed by six independently provisioned project keys (`GEMINI_API_KEY_4`…`GEMINI_API_KEY_9`). It runs the configured model cascade for each key before advancing, deduplicates identical secret values, and emits only sanitized error categories/key indexes. A 98-request and 84,000-token per-pulse budget (`runtime.max_api_calls_per_pulse` and `runtime.max_tokens_per_pulse`, raised sevenfold in 4.0) bounds the full seven-key/two-model traversal, which itself needs 14 requests. Actions workflows inject secrets only into the relevant steps; no key values are written to artifacts, state or logs. This reliability improvement does not change the global evolution-off guard.
