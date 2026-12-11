> **Non-normative research material.** This file is retained for historical context. It is not a specification, requirement, owner decision or source of status. Normative contracts are in `docs/AETHER_MOTIVATION.md`, `docs/AETHER_TRACE_SPEC.md` and `docs/ROADMAP.md`.

# Archive of the initial opinion: ideas for Aether motivation

**Status:** historical research draft. This file is not an instruction, specification or source of current status. The owner approved the updated architecture in the **R&A 3.0** cycle; the current decision is [AETHER_MOTIVATION.md](../AETHER_MOTIVATION.md).

The initial text was useful as a hypothesis, but contained outdated assumptions (in particular, that the graph was empty and drives were completely fixed). Implementation status must be taken from `docs/ROADMAP.md`, GROUND and TRACE.

## Preserved initial hypothesis

Four ideas were proposed:
1. Active Inference from pymdp — connect curiosity to knowledge gaps and graph uncertainty.
2. Prediction Error from ICM — compare predictions with actual measurements and direct attention to material discrepancies.
3. Reflexion — record structured lessons after errors and use them in subsequent decisions.
4. ProactiveAgent / agent-autonomy-kit — form a research agenda from new observations, not only external requests.

These ideas have been retained but refined:
- Surprise is not a reward for noise and is not evidence.
- Reflexion creates verifiable lessons/hypotheses, not automatically true facts.
- Proactivity is bounded by the goal hierarchy, actionability, budgets and safe permissions.
- Active Inference is used as a source of principles, without a mandatory dependency on pymdp/JAX.
- Self-motivation is separated from the right to self-modify.

## Decision

Develop functional self-motivation and Aether's own Research Goals within the existing GROUND/TRACE tracks. Do not create a separate parallel phase, replace the current cognitive architecture or enable evolution through this decision.

See the [approved specification](../AETHER_MOTIVATION.md), [catalog of nine projects](consciousness.md) and [brief summary](consciousness_short.md).
