> **Non-normative research material.** This file is retained for historical context. It is not a specification, requirement, owner decision or source of status. Normative contracts are in `docs/AETHER_MOTIVATION.md`, `docs/AETHER_TRACE_SPEC.md` and `docs/ROADMAP.md`.

# Research projects: consciousness, motivation and autonomous agents

This file catalogs nine research sources reviewed for Aether. It is not an integration specification. Approved architectural decisions, boundaries and implementation order are in [AETHER_MOTIVATION.md](../AETHER_MOTIVATION.md).

## Active Inference and workspace architectures

- [infer-actively/pymdp](https://github.com/infer-actively/pymdp) — Active Inference, belief updating and epistemic value. For Aether: borrow ideas for estimating information value; do not add the library/JAX as a runtime dependency at launch.
- [venturaEffect/the_consciousness_ai](https://github.com/venturaEffect/the_consciousness_ai) — experimental Global Workspace implementation. For Aether: compare attention-competition mechanisms with the existing Codelets/Global Workspace; do not port the architecture wholesale.
- [CTM-AI](https://consciousness-lab.github.io/) — Conscious Turing Machine, a set of specialized processes competing for a global workspace. For Aether: a theoretical reference, not a reason to multiply subsystems.

## Intrinsic motivation and curiosity

- [pathak22/noreward-rl](https://github.com/pathak22/noreward-rl) — Intrinsic Curiosity Module: prediction error as a novelty/surprise signal.
- [mhngu23/Intrinsic-Reward-Motivation-RL](https://github.com/mhngu23/Intrinsic-Reward-Motivation-RL) — collection of intrinsic-reward ideas: count-based exploration, episodic curiosity, RND and causal intrinsic reward.
- [Iskandor/MotivationModels](https://github.com/Iskandor/MotivationModels) — RL agents and motivation models; for Aether, the interaction principle between drives is more useful than adopting an RL stack.

## Self-reflection, proactivity and long-term tasks

- [Reflexion paper](https://arxiv.org/abs/2303.11366) and [rtj1/reflexive-llm-agent](https://github.com/rtj1/reflexive-llm-agent) — reflection on action outcomes and recording lessons in episodic memory.
- [thunlp/ProactiveAgent](https://github.com/thunlp/ProactiveAgent) — contextual proactivity and proposing tasks without an explicit request.
- [reflectt/agent-autonomy-kit](https://github.com/reflectt/agent-autonomy-kit) — long-term planning, resumption and progress tracking.

## Rules for using sources

1. Adopt principles and verifiable algorithmic ideas, not dependencies “by list”.
2. Do not treat repositories as verified components or as proof of the scientific validity of every implementation.
3. Any code reuse requires a separate review of licensing, security, supply chain, maintenance and necessity.
4. Motivational signals do not replace evidence and do not authorize code changes.

**Approved architecture:** [AETHER_MOTIVATION.md](../AETHER_MOTIVATION.md).
