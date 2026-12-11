# Reverse

## Aether Evolution Lab

This repository is the isolated research environment; production Reverse/Aether lives in [ecooorg/Aether_Reverse](https://github.com/ecooorg/Aether_Reverse). Lab commits never deploy to production.

A minimal, isolated Aether research agent now lives in [`aether_lab/`](aether_lab/README.md). It proposes a change to one deterministic algorithm, checks exact outputs, measures performance, records a Critic decision and retains evidence without modifying the production Reverse or committing candidates. See the lab README for setup and the manual GitHub Actions workflow.


Reverse is a compact, local-first analysis core for software investigation and optimization experiments. It provides a CLI and a standalone Model Context Protocol (MCP) stdio server. It focuses on deterministic observations, repeatable interleaved benchmarks, behavior checks, and typed, hash-chained research evidence rather than embedding an AI planner or reimplementing specialist reverse-engineering tools.

> **Project status:** the authoritative version, roadmap and verification state are in [Roadmap → Status at a glance](docs/ROADMAP.md#status-at-a-glance). Read [CAPABILITIES.md](docs/CAPABILITIES.md) before relying on any result.

## Requirements

- Node.js 22 or newer
- npm
- Optional: `ps` on Unix-like systems for process inventory and sampling

No Ghidra, Frida, Rizin, GDB, perf, eBPF, ETW, Instruments, or native compiler is required for the built-in features.

## Install from source

For contributors with a full Node toolchain:

```bash
git clone https://github.com/ecooorg/Evolution_Lab.git
cd Evolution_Lab
npm ci
npm run build
npm test
npm link
reverse --help
```

Run without linking: `node dist/cli-main.js --help`.

The repository owner applies changes through the GitHub web UI on an Android tablet (no local terminal). Verification is expected from GitHub Actions (Capabilities and related workflows), not from owner-side `npm` commands. See [GITHUB.md](docs/GITHUB.md) and AGENTS.md §3.0.

## Quick start

```bash
# Inspect a native executable header (ELF, PE, Mach-O)
reverse binary ./path/to/program --json

# Inventory source files and textual imports
reverse source ./my-project --json

# Read direct npm dependencies
reverse dependencies ./my-project --json

# List visible processes
reverse processes --limit 100 --json

# Sample one process for 3 seconds
reverse profile 1234 --duration 3000 --interval 250 --json

# Benchmark a command (no shell; use --arg once per argument)
reverse benchmark --command node --arg ./script.js --repeat 5 --timeout 30000 --json

# Check a command's exact output (arguments via --arg, expected values in a JSON file)
reverse validate --command node --arg ./script.js --expected ./expected.json

# Check local runtime and storage readiness
reverse doctor

# Start the MCP server
reverse mcp
```

Output is always JSON; `--json` is accepted and has no effect. Reverse stores evidence and benchmark artifacts under `~/.reverse` by default. Set `REVERSE_HOME` to choose another local storage directory, and `REVERSE_EXEC_TIMEOUT_MS` to change the timeout of the helper executables (`ps`, `tasklist`, `powershell`).

## CI diagnostics

All GitHub Actions workflows publish a ZIP artifact with detailed logs and a separate `AI-DEBUG-SUMMARY.md` artifact, including on failed runs. The summary prioritizes concrete compiler/runtime/assertion evidence over incidental keywords, lists TAP test names, command lines, file/line references, stack context, capability JSON failures/drift and JUnit failures, and distinguishes confirmed exit codes from missing markers. Duplicate evidence is intended to be correlated across logs and reports; recognized secret-like values are redacted. Paste it into an AI chat to diagnose most CI failures without attaching the full archive. See [GITHUB.md](docs/GITHUB.md) for artifact contents and limitations.

## MCP connection

Reverse implements the MCP JSON-RPC stdio transport and exposes 94 tools, including process inspection, interleaved benchmark suites, stored baselines, typed evidence, hash-chained research sessions, hypothesis promotion and artifact linking, static analysis and provider tools, the controlled optimization loop, runtime analyzers and the initial legacy Windows analysis (the exact list is in [MCP.md](docs/MCP.md)). MCP prompts and resources are served too, and an optional token-gated HTTP transport exists (see MCP.md). Command-running tools require `REVERSE_MODE=CONTROLLED_EXECUTION` and a command allowlist. Process inventory supports offset pagination; tool results are capped at 1 MiB.

Example client configuration:

```json
{
  "mcpServers": {
    "reverse": {
      "command": "node",
      "args": ["/absolute/path/to/reverse/dist/mcp-server.js"]
    }
  }
}
```

The server writes protocol messages to stdout. Do not add logging to stdout; diagnostics belong on stderr.

## Design principles

1. The model proposes hypotheses; Reverse reports observations and measurements.
2. Findings carry status, timestamp, host, coverage, limitations, and evidence references.
3. External analysis engines are providers, never silently simulated.
4. Commands execute locally. Reverse does not upload inspected binaries.
5. Reverse never modifies the original target: changes are applied only to isolated workspace copies, under `CONTROLLED_EXECUTION` with an explicit `confirm: true` (patch J). Benchmark/validation commands do execute user-supplied commands under the current user's permissions; over MCP they are off unless `REVERSE_MODE=CONTROLLED_EXECUTION` and `REVERSE_COMMAND_ALLOWLIST` are set (see docs/MCP.md).
6. A timing improvement is not proof of semantic equivalence.
7. Analogies and AI guesses are hypotheses, kept apart from facts and promoted only by same-session Validation or Benchmark evidence.
8. The legacy track is for open-source software or software whose developers and rights holders consent; see [SECURITY.md](docs/SECURITY.md).

## Project status

- **Done:** patches **A–L** (1.0 baseline), **M** (Windows, 1.2.x), **N** (old Linux, 1.3.x), **O** (Classic Mac / early macOS, 1.4.0), **P** (legacy Android, 1.5.22).
- **Partial:** **Patch Q** (2.0.x) — unified compatibility report envelope, in-tree knowledge query, newer-generation static inventory, MCP tools and CLI entrypoints. Full Q checklist (KB contradictions, environment registry, Merkle/Ed25519 export-verify, live-agent harness, single-file binary, full modern-OS oracles) remains explicit residual in CAPABILITIES.md and Audit 36.
- **Current product version:** **2.0.19** (Aether integration and maintenance; Patch Q remains partial). Green Capabilities baseline recorded for 2.0.5 as run **43426001819**.
- **Not a separate open product patch:** nothing after Q is on the roadmap; further work is maintenance or scoped deepening of Q residuals.

- **Where to start (people and AI assistants):** read [AGENTS.md](AGENTS.md), then the *Status at a glance* section of [docs/ROADMAP.md](docs/ROADMAP.md). See also [docs/CAPABILITIES.md](docs/CAPABILITIES.md), [docs/SECURITY.md](docs/SECURITY.md) and [docs/AUDIT.md](docs/AUDIT.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Capabilities and limitations](docs/CAPABILITIES.md)
- [Security model](docs/SECURITY.md)
- [MCP tool contract](docs/MCP.md)
- [Benchmark methodology](docs/BENCHMARKS.md)
- [GitHub publishing guide](docs/GITHUB.md)
- [Roadmap](docs/ROADMAP.md)
- [Audit log](docs/AUDIT.md) (newest audit first)


## Aether cognitive subsystem

Aether is an optional Python 3.12 subsystem for owner-directed cognitive orchestration, persistent memory, salience competition, a truth-valued knowledge hypergraph and safe Reverse inspection. It is isolated from the Reverse TypeScript CLI/MCP runtime and adds no npm runtime dependencies.

See [Aether architecture](docs/AETHER_ARCHITECTURE.md), [evolution safety](docs/AETHER_EVOLUTION.md), [GitHub Issues guide](docs/AETHER_CHAT_GUIDE.md) and [operations](docs/AETHER_OPERATIONS.md). Install its optional dependencies with `pip install -r aether/requirements.txt`.

Autonomous source evolution is disabled by default. Aether currently consolidates memory and indexes Reverse source; it will not mutate Reverse files until isolated worktree validation, metrics gates and rollback are implemented.


## Aether Owner Console

Aether includes a static installable PWA deployed through GitHub Pages. It displays the owner Issue conversation and recent Actions runs; messages are prepared in the browser and submitted by the owner in GitHub, so no personal access token or Gemini key is exposed to the page. See [the Owner Console guide](docs/AETHER_UI.md).
