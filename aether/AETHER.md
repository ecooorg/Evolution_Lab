# TECHNICAL SPECIFICATION

**Project:** Autonomous cognitive core `aether` within the `Reverse` agent repository  
**Architectural role:** `aether` is the **primary and leading module** in the existing `Reverse` repository. The core has its own continuous memory, internal drives (homeostasis), an owner communication interface through **GitHub Issues**, and authority to research, test and evolutionarily optimize the `Reverse` agent's code/prompts.  
**Runtime environment:** 100% on **GitHub** infrastructure (GitHub Actions + Git repository as long-term memory and evolution log + GitHub Issues as the UI).

---

## 1. Reference cognitive architectures and links (Reference Blueprints)

The AI assistant should draw on architectural patterns from the following four projects (adapting them for Python 3.12+ and the Gemini API without heavy external dependencies):

1. **Letta (formerly MemGPT)** — https://github.com/letta-ai/letta  
   * *Borrowed concepts:* Separation of **Core Memory** (a block of operational self-model always visible to the core) and **Archival/Recall Memory** (external database); **memory self-editing tools** (`core_memory_append`, `core_memory_replace`); and **Sleep-time compute** (background memory consolidation during idle periods).
2. **LIDA (Global Workspace Theory)** — https://github.com/topics/lida and the framework https://ccrg.cs.memphis.edu/framework.html  
   * *Borrowed concepts:* A cognitive cycle in which background detectors (**codelets**) compete to enter the narrow **Global Workspace** bottleneck according to a significance (**Salience**) formula, with inactive signals decaying (**Decay**).
3. **OpenCog Hyperon (AtomSpace & ECAN)** — https://github.com/trueagi-io/hyperon-experimental and https://github.com/opencog/atomspace  
   * *Borrowed concepts:* Representing knowledge about the world and the `Reverse` architecture as a hypergraph, where every fact/relationship has a **Truth Value** `(strength, confidence)` and **Short-Term Importance (`STI`)**; memory search uses **Spreading Activation** and logical contradiction resolution.
4. **The Consciousness Prior (Yoshua Bengio)** — https://github.com/AI-ON/TheConsciousnessPrior  
   * *Borrowed concepts:* Strict separation of a vast “subconscious” (the entire `Reverse` codebase and episode archive) from a tiny sparse **Conscious State** (a vector of 3–5 abstract factors), as well as **Mental Simulation / World Model Check** of consequences before any real code change.

---

## 2. Instructions before development (Discovery Phase)

Because `aether` is being integrated into the **existing `Reverse` repository**, before creating files the AI assistant must:

1. Inspect the current `Reverse` repository structure, dependencies (`pyproject.toml` / `requirements.txt`), entry points (CLI / Python API), input-task format and output-report format.
2. Preserve the ability to run `Reverse` manually while creating a unified control bridge for it at `aether/bridge/reverse_adapter.py`.
3. Identify the `Reverse` directories/files permitted for evolutionary experiments and list them in `aether/config/settings.yaml`.

---

## 3. Architectural boundaries and safety (Three access zones)

1. **Zone I — Protected Kernel (Immutable Core):**
   * Paths: `aether/core/`, `aether/llm/`, `aether/storage/`, `aether/comms/`, `aether/config/settings.yaml`, `.github/workflows/aether_*.yml`, `tests/aether/`.
   * Responsible for the cognitive cycle, owner communication gateway, API budget accounting, Critic logic and Git rollback.
   * **Absolute prohibition on self-modification.** Any patch touching these paths is blocked by `Critic` and `git_sync.py`.
2. **Zone II — Core State & Memory (Mutable State & Memory):**
   * Paths: `aether/state/`, `aether/memory/`.
   * The `aether` core itself may read and write these on every cycle.
3. **Zone III — Experimental Sandbox (`Reverse` + Core Skills):**
   * Paths: `Reverse` agent code/prompt/config directories (listed in `allowed_evolution_paths`) + `aether/skills/`.
   * The `aether` core has **full rights to experiment on `Reverse`**: refactoring, prompt and algorithm optimization, and creation of new analysis skills.
   * Every Zone III change must pass the `pytest` gate (`tests/aether/` + `tests/reverse/`) and metric checks before being committed (otherwise it is immediately rolled back with `git checkout`).

---

## 4. Owner communication interface (GitHub Issues Channel)

The system uses **GitHub Issues** as a two-way messenger/console (available on desktop and in the GitHub mobile app), without external servers or additional keys.

### 4.1. Dialogue mechanics (`aether/comms/github_issues.py`)

1. **Inbound channel (Owner → Core):**
   * The owner creates a new Issue or comments on an already-open Issue (for example, a pinned `🧠 Aether Direct Channel`).
   * `.github/workflows/aether_pulse.yml` is triggered by `issues: [opened]` or `issue_comment: [created]`.
   * **Authorization and anti-recursion:** the job runs **only** when this condition is met:
     `github.event.sender.login == github.repository_owner && github.actor != 'github-actions[bot]'`.
2. **Signal processing:**
   * The workflow passes `--issue-number` and `--stimulus` arguments to `aether.main` (and loads the latest `K=10` comments from the Issue using `gh issue view`).
   * The owner's message receives maximum priority (`source = "owner_issue"`, `urgency = 1.0`) and is guaranteed to win the competition for attention in the `Global Workspace`.
   * **Quick slash commands:**
     * `/status` — state summary (`workspace.json`, `homeostasis.json`, database statistics, latest `Reverse` experiments).
     * `/sleep` — force a memory-consolidation and reflection cycle.
     * `/experiment [goal]` — immediately launch a targeted `Reverse` optimization experiment, with tests and a report.
     * `/graph [query]` — search relationships and facts in the semantic knowledge graph (`knowledge_graph.json`).
     * Any free text is handled as a full dialogue, a request to run `Reverse`, or a research task.
3. **Outbound channel (Core → Owner):**
   * After state is saved to Git (`git_sync.py`), the core publishes its response to the same Issue using `gh issue comment <number> --body-file ...` (with `${{ secrets.GITHUB_TOKEN }}`).
   * The response uses structured Markdown: answer/work result, brief cycle telemetry (homeostasis values, token usage), and a commit SHA link if repository changes were made.

---

## 5. Detailed cognitive module specification (Implementing patterns from four architectures)

### 5.1. Self-editing memory (Letta / MemGPT pattern)

Implemented in `aether/state/workspace.json` and core tools:

* **`CoreMemory` (always in the model context, ~1,500-token limit):**
  * `persona`: the core's current self-identification, its primary mission (management and evolution of `Reverse`) and behavioral rules it has developed.
  * `owner_context`: key owner preferences and long-term instructions.
  * `active_focus`: current working hypothesis or active task (no more than 3 subtasks).
* **Memory self-editing functions (invoked by the model as Structured Actions):**
  * `core_memory_append(section, content)` — add an important observation to operational self-model memory.
  * `core_memory_replace(section, old_text, new_text)` — update/rewrite an obsolete belief or strategy of the core.
  * `archival_memory_search(query, limit)` — search the `episodes` and `reflections` tables in `memory.db`.

### 5.2. Codelet competition for attention (LIDA pattern)

Implemented in `aether/core/attention.py`:

* On each run, independent detectors (**codelets**) generate candidate signals (`Signal`):
  1. `OwnerCodelet` — checks for a new message from a GitHub Issue.
  2. `HomeostasisCodelet` — checks deviations of internal drives from their target ranges.
  3. `ReverseAnomalyCodelet` — checks recent `Reverse` run logs for errors, performance degradation or high token usage.
  4. `CuriosityCodelet` — finds unexplored `Reverse` files or knowledge-graph nodes with low `confidence`.
* Each signal receives a **Salience Score**:
  `Salience = 0.45 * Urgency + 0.30 * Novelty + 0.25 * Drive_Alignment`
  * `Urgency` (`0.0..1.0`): event urgency (`1.0` for `owner_issue`, `0.2..0.7` for internal impulses).
  * `Novelty` (`0.0..1.0`): novelty (inversely proportional to similarity with the latest 20 `episodes` records).
  * `Drive_Alignment` (`0.0..1.0`): how much the signal helps correct the current deficit in `homeostasis.json`.
* **Consciousness bottleneck:** only the **top 3 signals** with the highest `Salience` enter the `Global Workspace` (and then the `Reasoning` prompt). The others have their priority reduced (`decay *= 0.8`) or are discarded.

### 5.3. Semantic hypergraph with Truth Values (OpenCog Hyperon pattern)

Implemented in `aether/memory/knowledge_graph.json` and `aether/storage/db.py`:

* **Node structure (`Node`):** `id`, `type` (`module | function | prompt | pattern | bug | metric | concept`), `name`, `sti` (Short-Term Importance, `0.0..1.0`), `updated_at`.
* **Relationship structure (`Edge / Atom`):** `source`, `relation` (`depends_on | bottlenecks | optimized_by | breaks_when | implements`), `target`, **`strength`** (`0.0..1.0` — strength of the claim), **`confidence`** (`0.0..1.0` — how well it is supported by tests/experience), `evidence_count`.
* **Spreading Activation:** when a specific `Reverse` module is mentioned in the `Global Workspace`, the core increases its `sti` and recursively (up to 2 hops) brings related nodes with the highest `sti * confidence` product into context.
* **Contradiction resolution:** if a new Gemini inference contradicts an existing edge with `confidence > 0.75`, the core does not overwrite it; instead, it reduces the `coherence` homeostasis parameter and creates a task for experimental verification.

### 5.4. Low-dimensional hypothesis and Mental Simulation (Consciousness Prior pattern)

Implemented in `aether/core/critic.py` and `aether/core/sleep_engine.py`:

* Before any `Reverse` code or prompt change, the core must formulate a **Conscious Hypothesis** — a strictly compressed causal model with 4 Pydantic fields:
  * `target_component`: specific `Reverse` file/function;
  * `intervention`: substance of the change (1–2 sentences);
  * `expected_effect`: metric expected to improve (`latency`, `token_cost`, `accuracy`, `code_clarity`);
  * `risk_factors`: neighboring modules in the knowledge graph that may be affected.
* **Mental Simulation (preliminary Critic simulation):** a fast Critic model evaluates the hypothesis *before* editing files: checks path permissions, compares `risk_factors` with past failures in the `reflections` table and assigns an `approval_score`. If `approval_score < 0.7`, the experiment is rejected without spending resources on test execution.

### 5.5. Homeostasis and intrinsic motivation (`aether/core/homeostasis.py`)

Four numeric drives (`0.0..1.0`) are stored in `aether/state/homeostasis.json`:

1. `curiosity` — increases by `+0.08` for every “empty” pulse with no tasks; above `0.75`, it prompts the core to explore `Reverse` code through `repo_inspector.py`.
2. `coherence` — decreases when the knowledge graph contains contradictions or tests fail; below `0.50`, it triggers a fact review.
3. `efficiency` — recalculated from the moving average of token usage and `Reverse` execution time.
4. `reverse_mastery` — share of `Reverse` files indexed in `knowledge_graph.json` with `confidence >= 0.7`.

---

## 6. `Reverse` experiment lab (`aether/core/sleep_engine.py`)

Runs during the nightly cycle (`aether_sleep.yml`) or on the owner's `/experiment` command:

1. **Goal selection:** based on `reflections`, owner instructions and high-`sti` graph nodes, the Gemini deep model selects one file in the permitted `Reverse` zone and formulates a `Conscious Hypothesis`.
2. **Mental Simulation & Guardrails:** the Critic checks the path against allow/deny lists in `config/settings.yaml` and assesses risks.
3. **Isolated application and examination:**
   * The patch is written to the target `Reverse` file.
   * Run `pytest tests/aether/` (protected-core integrity) and `pytest tests/reverse/` (`Reverse` functionality and metrics).
4. **Verdict (Commit or Rollback):**
   * **Success (`exit_code == 0`):** update `knowledge_graph.json` (increase hypothesis `confidence` and `reverse_mastery`), append a record to `evolution_log` (`status = 'applied'`), and create a separate commit `evo(reverse): <brief description>`.
   * **Failure (`exit_code != 0`):** immediately run `git checkout -- <changed_files>`, record the failure reason in `reflections` (so the core does not repeat the same mistake), and record `rolled_back` in `evolution_log`.

---

## 7. Target repository structure and stack

* **Stack:** Python `3.12+`, `google-genai`, `pydantic`, `pytest`, `pyyaml`, `sqlite3`.
* **Gemini models** (configured in `aether/config/settings.yaml` with environment-variable overrides):
  * **Available models (owner statement, 2026-12-11):** every key configured in both repositories can use only `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite`; `MODEL_CASCADE_LIGHT` and `MODEL_CASCADE_STRONG` are both `gemini-3.5-flash-lite,gemini-3.1-flash-lite`. Do not add other model names to defaults.
  * `AETHER_FAST_MODEL`: current fast Flash/Flash-Lite family model (`gemini-3.5-flash-lite` or `gemini-3.1-flash-lite`) for codelets, Critic and Mental Simulation.
  * `AETHER_DEEP_MODEL`: current higher-tier Pro/Flash family model (currently also `gemini-3.5-flash-lite` or `gemini-3.1-flash-lite`) for owner responses, sleep-time reflection and generating optimization patches for `Reverse`.

```text
<Reverse_repository_root>/
├── .github/
│   └── workflows/
│       ├── aether_pulse.yml      # Pulse (cron) + instant chat through GitHub Issues + workflow_dispatch
│       ├── aether_sleep.yml      # Nightly sleep cycle: memory consolidation and Reverse experiment
│       └── aether_ci.yml         # CI: run all tests after manual commits/PRs
├── aether/                       # AUTONOMOUS CORE (PRIMARY REPOSITORY MODULE)
│   ├── config/
│   │   └── settings.yaml         # API/cycle limits, models, allowed_evolution_paths, protected_paths
│   ├── state/
│   │   ├── workspace.json        # CoreMemory (Letta) + top 3 Global Workspace signals (LIDA)
│   │   ├── homeostasis.json      # Drives: curiosity, coherence, efficiency, reverse_mastery
│   │   └── strategies.json       # Adaptive cognitive rules of the core
│   ├── memory/
│   │   ├── memory.db             # Local SQLite database (episodes, issue_conversations, reflections, evolution_log, budget)
│   │   └── knowledge_graph.json  # Knowledge hypergraph with Truth Values (strength, confidence) and STI (Hyperon)
│   ├── comms/
│   │   ├── __init__.py
│   │   └── github_issues.py      # Read Issue history, parse slash commands, publish replies through gh CLI
│   ├── bridge/
│   │   ├── __init__.py
│   │   └── reverse_adapter.py    # Control bridge: run Reverse, collect metrics, inspect its code
│   ├── skills/
│   │   ├── __init__.py
│   │   ├── base.py               # Base contract for pluggable core skills
│   │   └── repo_inspector.py     # AST analysis and indexing of Reverse modules in knowledge_graph.json
│   ├── core/
│   │   ├── __init__.py
│   │   ├── loop.py               # Main cognitive cycle
│   │   ├── attention.py          # Codelets + Salience calculation + Global Workspace selection
│   │   ├── critic.py             # Mental Simulation (Consciousness Prior) + path and budget checks
│   │   ├── homeostasis.py        # Internal drive dynamics
│   │   ├── sleep_engine.py       # Sleep-time compute + Reverse experiment lab
│   │   └── git_sync.py           # Safe commit, rollback, pull --rebase and push
│   ├── llm/
│   │   ├── __init__.py
│   │   └── gemini_client.py      # google-genai client (structured outputs, token accounting, limits)
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── db.py                 # SQLite initialization and queries (including WAL consolidation before commit)
│   │   └── schemas.py            # Pydantic models for all cognitive structures
│   └── main.py                   # CLI (--mode pulse|sleep|experiment|status, --issue-number, --stimulus, --dry-run)
├── tests/
│   ├── aether/                   # Tests for the aether core (protected)
│   └── reverse/                  # Reverse agent tests (experiment acceptance sandbox)
├── docs/
│   ├── AETHER_ARCHITECTURE.md    # Architecture, Salience/TruthValues mathematics, database schema
│   ├── AETHER_EVOLUTION.md       # Reverse experiment protocol and rollback mechanism
│   ├── AETHER_CHAT_GUIDE.md      # How to communicate with the core in GitHub Issues and slash commands
│   └── AETHER_OPERATIONS.md      # Secrets, Actions permissions (Read & Write) and commit monitoring setup
└── <existing Reverse agent folders and files>
```

---

## 8. GitHub Actions specification (`.github/workflows/`)

1. **`aether_pulse.yml`:**
   * Triggers: `schedule` (`cron: '*/30 * * * *'`), `issues: [opened]`, `issue_comment: [created]`, `workflow_dispatch`.
   * Concurrency: `group: aether-cognitive-lock`, `cancel-in-progress: false`.
   * Job condition (`if`):
     `github.event_name == 'schedule' || github.event_name == 'workflow_dispatch' || (github.event.sender.login == github.repository_owner && github.actor != 'github-actions[bot]')`
   * Permissions: `permissions: { contents: write, issues: write }`.
   * Environment variables: the primary `GEMINI_API_KEY` and ordered project fallbacks `GEMINI_API_KEY_4`…`GEMINI_API_KEY_9` are injected into pulse/sleep model steps, together with `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}`. Secret values are never written to logs or the sandbox.
2. **`aether_sleep.yml`:**
   * Trigger: `schedule` (`cron: '0 3 * * *'`), `workflow_dispatch`.
   * Concurrency: `group: aether-cognitive-lock`, `cancel-in-progress: false`.
   * Permissions: `permissions: { contents: write, issues: write }`.
   * Runs `python -m aether.main --mode sleep` (memory consolidation, SQLite database `VACUUM`, one safe `Reverse` experiment, `git push` and publication of a morning report to the pinned Issue if present).
3. **`aether_ci.yml`:**
   * Trigger: `push` / `pull_request` for manual commits; runs `pytest`.

---

## 9. Documentation and acceptance criteria (Definition of Done)

The AI assistant must create all documentation in `docs/` (`AETHER_ARCHITECTURE.md`, `AETHER_EVOLUTION.md`, `AETHER_CHAT_GUIDE.md`, `AETHER_OPERATIONS.md`), update the root `README.md` and confirm readiness with these checks:

1. Successful local execution of `python -m aether.main --mode status` and `--mode pulse --dry-run --stimulus "/status"`.
2. All tests in `tests/aether/` pass (including tests prohibiting self-modification of protected paths and requiring rollback after a failed experiment), as do all tests in `tests/reverse/` (including a basic `Reverse` smoke test if the repository did not already have one).
3. All `.github/workflows/aether_*.yml` YAML files are valid.
