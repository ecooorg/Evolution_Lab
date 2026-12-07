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

## Boundaries

All of `.github/workflows/`, `aether/core/`, `aether/llm/`, `aether/storage/`, `aether/comms/`, configuration and Aether tests are protected. Evolution is disabled by default. The current sleep cycle consolidates memory and indexes Reverse; it does not edit source code.


## Memory self-editing and sleep-time compute

When Gemini is configured, an owner-message turn may return a structured reply plus up to five memory actions. The action gate permits append to owner_context/active_focus and replacement only in owner_context; it rejects empty, oversized, malformed or disallowed actions. The CoreMemory size limit is checked before each write.

The nightly sleep cycle consolidates SQLite history, indexes Reverse source, checkpoints the WAL and may ask Gemini for a reflection. Reflections are archival records, not verified facts or authorization to change source code.


## Conscious hypothesis and Critic

The /experiment command can request a compact ConsciousHypothesis from the deep Gemini model: one target component, one intervention, an expected effect and explicit risks. The Critic checks the target against protected paths and the configured allowlist, then performs a static historical-risk simulation. An approved proposal is not an authorization to edit code; source evolution remains disabled until R-21 is closed.


## Isolated source evolution

The evolution module is implemented behind evolution_enabled=false. It requests a one-file diff for an allowlisted Reverse module, rejects protected or unsafe paths, applies it in a detached worktree, runs baseline/candidate npm and pytest gates, checks validation runtime, and uses a fast-forward-only direct-main push guarded by the inspected SHA. Failed post-push CI can trigger a normal revert commit. The pipeline has not yet been exercised with evolution enabled; R-21 remains open.
