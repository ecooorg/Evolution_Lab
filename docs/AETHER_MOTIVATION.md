# Aether — Specification for Intrinsic Motivation and Long-Term Goals

| Field | Value |
|---|---|
| Document | `docs/AETHER_MOTIVATION.md` |
| Revision | 1.0, approved by the owner on 2026-12-08 |
| Architectural cycle | **R&A 3.0 — final preparation for launching motivation and evolution** |
| Scope | Integration into GROUND G5–G7 and TRACE T0–T8; no separate phase or parallel track is created |
| Related documents | `docs/AETHER_GROUNDING_SPEC.md`, `docs/AETHER_GROUNDING_ROADMAP.md`, `docs/AETHER_TRACE_SPEC.md`, `docs/AETHER_TRACE_ROADMAP.md` |

## 1. Decision and boundaries

The owner approved the direction: develop Aether as a system with a continuous internal model of itself and its environment, memory of experience, intrinsic motivation, its own long-term research goals and a verifiable ability to improve its methods.

The goal of this decision is **functional self-motivation**, not a claim of subjective consciousness. The architectural properties described here do not prove phenomenal consciousness, feelings or experiences.

Motivation and the right to self-modify are strictly separated:
- motivation may propose, rank and explain research tasks;
- the planner may perform only permitted read-only research within budgets;
- Critic and evidence gates independently evaluate hypotheses and candidates;
- source-code changes are possible only through the existing TRACE launch protocol and fresh explicit owner authorization;
- motivation cannot change the allowlist, protected paths, thresholds, autonomy, gates, budget or evolution switch.

**No clause in this document authorizes setting `evolution_enabled`, raising the autonomy level or starting live evolution.** Evolution remains disabled as of approval.

R&A 3.0 is a strategic/architectural documentation revision and the name of the new preparation cycle. It is **not** npm/product semver and does not change product semver by itself. Under a separate owner instruction, the product version was moved to the 3.1.x line; the current version at the time of this document is 3.1.3. GROUND and TRACE target versions remain phase milestones.

## 2. Integration of the nine researched projects

Adopt ideas, algorithmic principles and evaluation criteria; do not add the nine projects as runtime dependencies or copy their architectures wholesale.

| Source | Adopted idea | Decision for Aether |
|---|---|---|
| `infer-actively/pymdp` | Active Inference, belief updating, epistemic value, expected value of actions | Adapt as a lightweight deterministic estimate of information value and expected utility; do not add pymdp/JAX at launch |
| ICM / `pathak22/noreward-rl` | Prediction error as a surprise signal | Add a prediction before measurement and compare it with the observation; the signal only raises research priority, is not evidence and does not reward noise |
| `mhngu23/Intrinsic-Reward-Motivation-RL` | Novelty, episodic curiosity, RND and causal motivation | Adopt novelty with repeat decay and controllability/influence estimates; do not require RL/RND as runtime components |
| `Iskandor/MotivationModels` | Interaction between multiple motivational signals | Develop Aether's existing drives; do not add a separate PPO/A2C/DDPG stack |
| `reflexive-llm-agent` / Reflexion | Post-action reflection and structured lessons in episodic memory | Formalize Action → Observation → Evaluation → Reflection → Memory → Strategy Update; lessons are reviewed and do not automatically become facts |
| `thunlp/ProactiveAgent` | Contextual proactivity and proposing tasks without a request | Use the current pulse and available events/changes to form an agenda and proposals for the owner |
| `reflectt/agent-autonomy-kit` | Long-term tasks, resumption and progress tracking | Use as an architectural reference for Research Goals; do not add a second autonomous executor |
| `venturaEffect/the_consciousness_ai` | Competition for limited global attention | Preserve and improve existing Codelets/Global Workspace; do not port a new GWT architecture |
| CTM-AI | Multiple specialized processes competing for a global workspace | Use as a theoretical lens; do not multiply cognitive subsystems without demonstrated need |

The earlier research notes were removed in 4.19 (see git history). External repositories are research sources, not dependencies, verified components or endorsements of their quality/safety. Any code reuse requires a separate review of licensing, freshness, supply chain, compatibility and necessity.

## 3. Motivation model

### 3.1. Existing drives

Preserve the four existing drives as base dimensions:
- **Curiosity** — meaningful knowledge gaps and the value of researching them.
- **Coherence** — contradictions, inconsistency and insufficiently supported models.
- **Efficiency** — opportunities to improve results/cost under reliable comparable measurements.
- **Reverse Mastery** — gaps in understanding Reverse, its architecture and tools. Existing `allowlist_mastery` remains a separate operational competency and is not merged with Reverse Mastery.

Do not replace them with a rigid formula or increase values based only on LLM text. Signals must come from typed observations, the graph, the ledger and verifiable episodes.

### 3.2. Growth as an aggregate assessment

Introduce **Growth** not as a fifth need, but as an assessment of a task's long-term contribution to Aether's actual capabilities: knowledge quality, forecast reliability, strategy efficiency, coverage of understanding and ability to achieve Owner Goals. Growth is not equal to the number of actions, hypotheses, tokens or commits.

### 3.3. Components of task scoring

Conceptual model:

`MotivationScore = f(KnowledgeGap, InformationGain, PredictionError, Novelty, GoalRelevance, GrowthPotential, Actionability, ResourceCost, Risk, EvidenceQuality)`

This specifies factors; it is **not an approved numerical formula**. G5 must define normalization, weights, source trust, calibration and deterministic tie-breaks. Until then, any aggregate score remains shadow-only. Incomparable quantities must not be summed without normalization.

G5-10 implemented a preliminary `motivation@1` version: positive weights — Knowledge Gap 0.14, Information Gain 0.14, Prediction Error 0.10, Novelty 0.08, Goal Relevance 0.18, Actionability 0.16, Evidence Quality 0.20; Resource Cost and Risk penalties — 0.10 each. This is an initial hypothesis for shadow evaluation, not an approved policy or reward. It does not control live attention selection or authorize actions. Weights may be revised only against a pre-labelled dataset and pre-established G5/G7 criteria.

- **Knowledge Gap:** importance of the gap, not merely the absence of a node.
- **Information Gain:** expected reduction in uncertainty from a specific permitted observation.
- **Prediction Error / Surprise:** deviation of an observation from a prediction recorded in advance, adjusted for measurement noise.
- **Novelty:** difference from known episodes, with decay for repeated novelty.
- **Goal Relevance:** contribution to Owner/System/Development/Research Goals.
- **Growth Potential:** expected durable improvement in future capability.
- **Actionability:** whether Aether can obtain a useful signal or affect the situation through an available safe action.
- **Resource Cost:** time, Actions, tokens, compute and attention.
- **Risk:** operational, evidential, security and regression risk.
- **Evidence Quality:** origin, freshness, coverage, contradictions and input uncertainty.

Simulations, LLM reasoning and counterfactual scenarios do not raise evidence levels and cannot independently confirm an improvement.

**G5-11 implementation (3.1.6, exact-SHA CI pending).** Before each planned M-05 source-inventory measurement, Aether stores the predicted duration, code fingerprint and noise model in `prediction_records`. With at least seven same-host/repository/code-fingerprint samples, sigma uses robust MAD; otherwise the metric registry noise floor is used. After measurement, Prediction Error is normalized by the larger of sigma and the noise floor and clipped to `[0,1]`. Repeated target/metric pairs decay novelty geometrically (`0.5^repeat_count`, floor `0.05`). Predictions are immutable once registered; results do not raise evidence quality or authorize actions.

## 4. Goal hierarchy

Aether must distinguish four classes of goals:

1. **Owner Goals** — goals and constraints set by the owner; highest priority within the security policy.
2. **System Goals** — operability, memory integrity, correctness, security and budget compliance.
3. **Development Goals** — durable development of Aether's own knowledge, models and strategies.
4. **Research Goals** — questions Aether independently identifies as significant and proposes to investigate.

A Research Goal may be created without an external request, but it:
- must contain rationale, expected value, uncertainty, budget, a safe verification method and a stop condition;
- must be linked to one or more higher-level Owner/System/Development Goals;
- cannot cancel, override or bypass owner goals or system constraints;
- creates a proposal/record by default, not permission to act;
- is reviewed, paused or closed when it becomes irrelevant, no safe method is available or its budget is exhausted.

## 5. Closed-loop self-motivation

Target functional loop:

`Observe → Update World/Self Model → Detect Need → Generate Candidate Goals → Score & Prioritize → Plan → Safety/Critic Gate → Allowed Action → Measure → Evaluate → Reflect → Memory/Strategy Update`

Every transition must leave a structured trace: input observation/evidence IDs, prediction, selected goal, priority rationale, cost, result, uncertainty and subsequent reflection.

The right to take no action is mandatory behavior. If no significant task exists, data is insufficient, risk/cost is high or the budget is exhausted, the correct result is `no_action` / wait, not artificially generated activity.

## 6. Reflexion and learning from experience

For significant actions, failed hypotheses, unexpected results and rollbacks, create a structured lesson:
- context and goal;
- original prediction and its confidence;
- observed result and evidence references;
- discrepancy and likely causes, with explicit uncertainty;
- what should change in future strategy;
- scope of applicability and expiry;
- lesson verification status.

Lessons are stored as hypotheses/episodic conclusions, not facts. Reuse is checked by Critic for relevance and contradictions. A failure must not automatically trigger another attempt; retry and stop limits are mandatory.

## 7. Protection against Goodhart's law and pathological activity

Mandatory principles:
- **Evidence first:** a motivational signal never replaces evidence.
- **Novelty decay:** repeating the same research does not create an unlimited reward.
- **Noise-aware surprise:** noise, an unstable baseline and incomplete coverage do not create positive motivation.
- **Actionability:** do not loop indefinitely on problems for which no safe intervention is available.
- **Resource budgets:** hard limits on pulse, time, Actions, model calls and retries.
- **Goal consistency:** priorities must align with the goal hierarchy.
- **Uncertainty preservation:** `undetermined` is valid and preferable to unjustified confidence.
- **No activity reward:** the number of actions, hypotheses and tokens is not a reward by itself.
- **No self-authorized escalation:** motivation does not raise autonomy or change safety.
- **Fail closed:** malformed, stale, noisy or untrusted inputs are excluded from control signals.

## 8. Implementation stages

| Stage | Scope |
|---|---|
| G5 | Typed motivational signals, gap detection, novelty, prediction/error, actionability, Growth proxy; shadow planning |
| G6 | Critic evaluates origin and quality of motivational grounds, reviews Reflexion lessons and choice explainability |
| G7 | Soak, checks for drift/loops/excess activity, owner report; motivation remains shadow until separately authorized |
| T0 | Freeze contracts, goals, budgets, metrics and owner decisions |
| T1 | Extend prior family/PSI to motivational-signal confidence; test robustness under prior changes |
| T2 | Integrate the motivational planner into the safety envelope; separate proposal/read-only actions/source mutation |
| T3 | Launch gate checks evidence and drills; motivation is not itself a gate and does not replace ELG |
| T4–T6 | Retrodiction, lesson analysis, robustness and motivational-decision bias audits |
| T8 | Only after separate acceptance, evaluate broader initiative/autonomy within the ladder; this does not automatically authorize level C |

The GROUND and TRACE order does not change. Motivation work does not create a new parallel track or permit skipping phase dependencies.

## 9. Shadow → owner-visible → bounded active

1. **Shadow:** computes signals and rankings without changing pulse, chat, planner, factual memory or evolution.
2. **Owner-visible:** presents proposals and reasons in reports; the owner can assess their quality.
3. **Bounded active:** after criteria and a separate decision, permits only listed safe read-only research within budget.
4. **Source evolution:** separate TRACE T3 process; requires all ELG-1…ELG-9 and a fresh explicit owner instruction.

Each mode transition is a separate change with tests, run IDs, rollback plan and an exact list of permitted actions. Missing configuration preserves previous behavior.

## 10. Acceptance criteria for the motivation loop

Before leaving shadow, the following must be defined and measured:
- ranking quality on a labelled set of goals/observations;
- share of proposals with valid evidence and correct provenance labels;
- prediction-error calibration adjusted for noise;
- repeatability/novelty decay and absence of recurring loops;
- share of `no_action` decisions when no useful safe task exists;
- alignment with the goal hierarchy and explainability of choices;
- budget and model-call compliance;
- robustness under changes in priors, evidence order and inputs;
- no bypass of Critic, allowlist, protected ring or ELG;
- ability to reproduce a decision from its stored trace.

Numerical thresholds are approved in the corresponding G5/G6/G7 and T0/T1/T2 tasks **before** results are evaluated. Do not tune thresholds after the fact.

## 11. Non-goals and constraints

- Do not claim that Aether has subjective consciousness, emotions or human needs.
- Do not require neural-network weight training, RL policy training, JAX/PyTorch or an external algorithm database.
- Do not replace existing Codelets, Global Workspace, Homeostasis, Hypergraph, Memory, Sleep Engine, Critic or the TRACE safety protocol.
- Do not give Aether the right to modify its protected ring, security settings, tests/gates or permitted paths.
- Do not run unbounded background research or treat continuous activity as evidence of development.

## 12. Research links

- [pymdp](https://github.com/infer-actively/pymdp) — Active Inference.
- [ICM / noreward-rl](https://github.com/pathak22/noreward-rl) — curiosity and prediction error.
- [Intrinsic Reward Motivation RL](https://github.com/mhngu23/Intrinsic-Reward-Motivation-RL) — novelty and causal intrinsic rewards.
- [MotivationModels](https://github.com/Iskandor/MotivationModels) — motivation models.
- [Reflexion paper](https://arxiv.org/abs/2303.11366) and [reflexive-llm-agent](https://github.com/rtj1/reflexive-llm-agent) — reflection and episodic memory.
- [ProactiveAgent](https://github.com/thunlp/ProactiveAgent) — proactive task proposals.
- [agent-autonomy-kit](https://github.com/reflectt/agent-autonomy-kit) — long-term planning.
- [the_consciousness_ai](https://github.com/venturaEffect/the_consciousness_ai) — Global Workspace.
- [CTM-AI](https://consciousness-lab.github.io/) — Conscious Turing Machine.

These links identify researched sources; they do not confirm implementation quality, freshness or production suitability.

**G5-12 implementation (3.1.7, exact-SHA CI pending).** Goal records persist the hierarchy Owner > System > Development > Research. Owner/System goal creation requires owner authorization; Development Goals must descend from Owner/System; Research Goals must descend from a higher-level goal and are created as proposals. Owner approval changes proposal status to `accepted` but never grants execution authority. Every goal requires rationale, expected value, uncertainty, budget, safe method and stop condition. Ranking is deterministic and hierarchy-first; score only breaks ties within a level.

**G6-09 structured Reflexion (3.1.8, exact-SHA CI pending).** `reflexion@1` records prediction, observed result, cause hypothesis and uncertainty, lesson, applicability, evidence IDs, outcome and expiry. Records require existing E1+ evidence. Critic retrieves only active, unexpired lessons for the exact component/metric with cause uncertainty ≤0.5; mismatched applicability, missing evidence or high uncertainty is ignored. Any open graph contradiction is a hard Critic rejection. A lesson informs review; it does not itself execute a plan or alter source.

## 13. Audit 2 (owner, 2026-12-12): decisions

Source: `archive/AUDIT2_MOTIVATION_AND_SELF_IMPROVEMENT_arch.md`. Task ledger: NEXT.md (AD-1 to AD-3).

- **Already here, not new work:** Global Workspace, Homeostasis, Codelets, Hypergraph, Reflexion lessons, `goals.py` (hierarchy by `parent_goal_ids`, stop condition, budget, evidence, Research Goals as proposals), `motivation@1` (the audit's weighted score, shadow, section 4), the closed loop (section 5), the acceptance criteria (section 10) and the Evolution safety chain.
- **Apply now:** a read-only deterministic Self-Model snapshot from measurements (AD-1); EV-11 already scores Aether's own prediction quality.
- **Plan:** goal lifecycle (AD-2); audit experiments A, B, C as G7 soak criteria (AD-3); capability self-assessment only from measured test sets, never from model statements.
- **Do not apply:** six new engines (IME, AGG, LTPE, MCE, ELE, SME) as an "ADI" layer: they duplicate the modules above and section 11 forbids replacing them; the fixed 7-term formula M(g) (section 4: weights need a labelled set, incomparable terms are not summed); the stage names M1 to M6 (they collide with metric ids M-03 to M-06 and patches M to Q); motivation before evolution as a strict order (both stay in shadow or the test lane; the owner's goal is evolution); open-ended change of the goal-selection method itself (raises autonomy; owner decision).
