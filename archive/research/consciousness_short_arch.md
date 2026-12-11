> **Non-normative research material.** This file is retained for historical context. It is not a specification, requirement, owner decision or source of status. Normative contracts are in `docs/AETHER_MOTIVATION.md`, `docs/AETHER_TRACE_SPEC.md` and `docs/ROADMAP.md`.

# Aether intrinsic motivation — brief

Approved architecture: [AETHER_MOTIVATION.md](../AETHER_MOTIVATION.md).

**Goal:** functional self-motivation and its own long-term Research Goals. This is an engineering goal, not a claim about subjective consciousness.

**Best ideas from the nine sources:**
- pymdp — Active Inference and information value;
- ICM / noreward-rl — prediction error and surprise adjusted for noise;
- Intrinsic-Reward-Motivation-RL — novelty, episodic curiosity and causal motivation;
- MotivationModels — interaction between drives;
- Reflexion — structured lessons from experience;
- ProactiveAgent — proactive task proposals;
- agent-autonomy-kit — long-term goals and task resumption;
- the_consciousness_ai — competition for the Global Workspace;
- CTM-AI — specialized processes and distributed attention.

**Integration:** GROUND G5–G7 (motivational signals, Reflexion, shadow evaluation), TRACE T0–T3 (contracts, uncertainty, safety envelope, launch gates); further retrodiction and audit work belongs to T4–T8.

Existing Codelets, Global Workspace, Homeostasis, Hypergraph, Memory, Sleep Engine and Critic are retained. External projects are not added as runtime dependencies without separate justification.

**Hard boundary:** motivation may propose and rank tasks, but it cannot change safety rules or authorize source evolution. Evolution remains `evolution_enabled: false` until all ELG-1…ELG-9 gates pass and a fresh explicit owner decision is received.

Initial opinion — [archive](consciousness_opinion.md); full catalog — [consciousness.md](consciousness.md).
