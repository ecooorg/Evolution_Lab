# Aether operations

## Repository roles

- `ecooorg/Aether_Reverse` is the production Reverse/Aether repository and owns runtime workflows.
- `ecooorg/Evolution_Lab` is the isolated experiment repository; lab candidates are evidence only and are not deployed to production.

## Required repository configuration

In `ecooorg/Aether_Reverse`, configure these seven Actions secrets: `GEMINI_API_KEY`, `GEMINI_API_KEY_4`, `GEMINI_API_KEY_5`, `GEMINI_API_KEY_6`, `GEMINI_API_KEY_7`, `GEMINI_API_KEY_8` and `GEMINI_API_KEY_9`. The direct Gemini client tries configured, distinct keys in this order and runs the configured model cascade per key. The separate research repository is `ecooorg/Evolution_Lab`; its lab workflow has its own matching secret mappings. Status and slash-command paths do not require a model key; without any configured key, Aether stores the message and posts an explicit unavailable response. Owner pulse, sleep, smoke and isolated test-evolution Actions steps receive the same seven ordered secrets. The candidate sandbox receives none of them.

Per-pulse budgets are 98 API requests and 84,000 tokens (seven times the previous ceilings); usage is recorded in SQLite. The controlled test-evolution ceiling is 147 cumulative attempts (up from 21). Production evolution remains disabled. The nightly sleep workflow also uses the secret for optional reflection/consolidation; if the key is absent, it completes deterministic consolidation without a model call.

GitHub Actions must have read/write access to repository contents and issues for state commits and issue comments. The current workflows persist only Aether state and graph files; autonomous Reverse source evolution is disabled.

## Iteration evidence signing

The G3/G5/G7 iteration verifier requires a pinned Ed25519 public key. The repository contains the signing/verification helper, fail-closed tests, and the owner-only `.github/workflows/aether_sign_iterations.yml` workflow. The remaining gap is that source workflows do not yet emit the required `iteration-evidence.json` batches with distinct scenario and independent Critic run IDs. The owner reports that the matching PEM values are configured in GitHub Actions:

- Secret: `AETHER_ITERATION_SIGNING_PRIVATE_KEY` — private Ed25519 PEM exposed only to the dedicated owner-approved signing step.
- Variable: `AETHER_ITERATION_TRUSTED_PUBLIC_KEY` — matching public Ed25519 PEM used by the read-only verifier.

The signature binds the gate, scenario, iteration/run IDs, source SHA, evidence IDs/digest, time model and Critic result. Missing keys, invalid signatures, duplicate scenarios and reused evidence IDs fail closed. Never commit either key or print key material in Actions logs. These keys do not authorize candidate execution or autonomous evolution.

## Run locally

```bash
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r aether/requirements-dev.txt
python -m aether.main --mode status
python -m aether.main --mode pulse --dry-run --stimulus /status
pytest -q tests/aether tests/reverse
```

Set `AETHER_DB_PATH` to place SQLite state outside the checkout. Do not commit API keys, private binaries or user data.


## Evolution safety

Do not enable evolution_enabled until a controlled end-to-end trial has demonstrated candidate rejection, successful candidate validation, fast-forward push and workflow-triggered revert. The Aether Actions workflows require contents: write for state persistence and the revert guard; repository branch protection may still reject a direct push, in which case the candidate is discarded. Never use force-push.


## Aether iteration manifests and owner transport

The GROUND iteration verifier uses a repository-pinned Actions public-key variable as its trust anchor; signed manifests bind the gate, scenario, iteration/run IDs, source SHA, evidence references/digest, time model and independent Critic result. The signing private key is not stored in Git. Missing key material, signature mismatch, reused evidence IDs and duplicate scenarios fail closed. The owner reports the paired Actions secret and variable are configured; signed real-scenario acceptance still cannot proceed until real scenario artifacts and independent Critic runs exist.

The Owner Console PWA is public static content, while its chat data and mutations are private Worker API operations. The Worker must return `401` for unauthenticated private endpoints; no private owner message may be sent to GitHub Issues. The owner explicitly reported installed-PWA OAuth and private send/reply acceptance as PASS; deployment success remains distinct from that manual acceptance.
