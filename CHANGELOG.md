## Unreleased — Seven-project Gemini carousel and repository identity

- Identify `ecooorg/Evolution_Lab` as the isolated research repository and `ecooorg/Aether_Reverse` as production.
- Rotate model-backed lab proposals across `GEMINI_API_KEY` and `GEMINI_API_KEY_4` through `_9`; send credentials in the API header rather than the URL.
- Map all seven Actions secrets into the lab workflow and run model-backed trials when any carousel key is configured.
- Add deterministic tests for key order, de-duplication, seventh-key fallback and secret redaction.

## Unreleased — Add isolated Aether Evolution Lab

- Add a small Aether research loop with Gemini proposal adapter, bounded candidate syntax, deterministic output checks, median runtime measurement, Critic decision and retained JSON evidence.
- Keep the experiment target separate from the production Reverse source; candidate promotion and Git writes are disabled.
- Add credential-free unit tests and a manual Actions workflow for optional model-backed trials.

## 2.0.49 — Verify rollback by exact remote ancestry

- Confirm the pushed revert commit contains the expected revert marker locally.
- Fetch remote main and verify the exact revert commit is an ancestor of the remote branch, tolerating a later concurrent commit without relying on a log grep over the tracking ref.
- Assert the verification message in the real rollback integration test.

## 2.0.48 — Set the GitHub Actions rollback identity

- Configure the Actions bot name and email before `git revert` so a workflow-run rollback can create its commit from a clean checkout.
- Extend the disposable rollback integration test to unset local committer identity before invoking the script.
- Remove the first failed negative-test candidate before retrying the real workflow drill.

## 2.0.47 — Make the rollback harness fixture-safe

- Fall back to the checked-out repository settings when a disposable bare-repository fixture does not contain a settings file.
- Keep this legacy test repository's Critic allowlist flat; nested `**` parity is tested and enforced in the current production repository.

## 2.0.46 — Sync the rollback test harness with the shared path policy

- Read the evolution allowlist and maximum changed-file count from repository settings in the real rollback workflow.
- Add the shared segment-aware `**` matcher and include script changes in Aether CI path triggers.
- Prepare the disposable repository for a real workflow-run rollback drill; production evolution remains disabled.

## 2.0.45 — Harden Aether autonomous evolution gates

- Execute baseline and candidate validation only in a disposable Docker sandbox with Node 22 / Python 3.12, no network, no host secrets, read-only source input, 1 GiB writable tmpfs, resource limits and bounded output/time.
- Build and smoke-test the sandbox in Aether CI; verify the real GitHub workflow token can dispatch and observe a child workflow.
- Explicitly dispatch Aether CI, Capabilities, Structure and Supply chain after a candidate push; wait for the exact candidate SHA and fail closed on missing, failed or timed-out checks.
- Add a one-time non-mutating exact-SHA acceptance workflow for all four remote gates; verify real GITHUB_TOKEN dispatch with a child workflow. The acceptance passed for Aether CI, Capabilities, Structure and Supply chain on commit `8cb0bb7ee192d02dfb825f7a5d6a626ac5efd3d9`.
- Add an idempotent, race-aware remote rollback script and manual exact-SHA rollback dispatch; test the script against a disposable bare Git remote and exercise dispatch/rollback logic with a fake GitHub CLI.
- Exercise the real GitHub rollback workflow's refusal path against a non-evolution SHA and verify `main` remains unchanged; keep `evolution_enabled: false` until a successful remote revert drill and a complete live model-generated candidate trial pass.
- Synchronize package, lockfile, core, server and documentation version metadata.

## 2.0.44 — Verify Aether private chat end to end

- Record owner-confirmed GitHub OAuth sign-in, protected private chat messaging, Gemini-backed reply and conversation persistence after page reload.
- Record the successful live Gemini direct-authentication and model-cascade smoke run (47848371504) without exposing credentials or response payloads.
- Keep autonomous source evolution disabled until a separate controlled evolution trial and acceptance gate pass.
- Synchronize package, lockfile, core, server and documentation version metadata.

## 2.0.43 — Add an explicit live Gemini authentication gate

- Add a manual GitHub Actions smoke workflow that tests direct Gemini authentication and the configured model cascade without exposing key material or response content.
- Keep the smoke test opt-in so normal CI does not consume Gemini API quota.
- Bump package, lockfile, CLI/MCP and server metadata versions together.

## 2.0.42 — Aether deployment hardening and version synchronization

- Synchronize `package.json`, `package-lock.json`, `src/core-version.ts`, `server.json` and Roadmap to version 2.0.42; preserve the TypeScript printer's exact newline format.
- Allow the private-message workflow to use `AETHER_CHAT_URL` as a fallback when `AETHER_API_URL` is not separately configured.
- Correct the Aether deployment README for organization-restricted `APP_CLIENT_ID` / `APP_CLIENT_SECRET` names and manually configured Worker URL Variables.
- Record the successful Cloudflare Worker and Pages deployments while keeping OAuth, Gemini live authentication and private-message round-trip explicitly unverified.
- Keep autonomous source evolution disabled pending live end-to-end validation.

## 2.0.41 — Version metadata and deployment verification correction

- Synchronize `src/core-version.ts`, `server.json` and the Roadmap dashboard with package version 2.0.41 so MCP initialize and capability checks report a consistent version.
- Record successful Worker and Pages deployments while explicitly leaving OAuth, Gemini authentication and private-message round-trip pending live verification.

## 2.0.41 — Support restricted GitHub App credential names

- Read GitHub App Client ID from the `APP_CLIENT_ID` repository secret.
- Read GitHub App Client Secret from the `APP_CLIENT_SECRET` repository secret.
- Keep Worker runtime bindings named `GITHUB_APP_CLIENT_ID` and `GITHUB_APP_CLIENT_SECRET`; only the GitHub Actions secret names change.

## 2.0.40 — Fix Aether Worker deployment permissions

- Discover and reuse the existing AETHER_CHAT KV namespace directly through the Cloudflare API.
- Remove deployment-time writes to GitHub repository Variables using the restricted GITHUB_TOKEN.
- Print the deployed Worker URL and exact repository Variables that must be configured manually.

## 2.0.39 — Fix Cloudflare KV deployment

- Remove the unsupported Wrangler `--json` flag from KV namespace creation.
- Parse the namespace ID from Wrangler's documented creation output and fail with a clear diagnostic if it is unavailable.
- Keep the Cloudflare Worker deployment blocked only by actual configuration or deployment errors.

## 2.0.38 — Encrypt private conversation storage

- Encrypt each private chat message and assistant response with AES-GCM before writing it to Cloudflare KV; decrypt only inside the authenticated Worker.
- Keep encrypted workflow dispatch, encrypted HttpOnly sessions and private-memory isolation.
- Extend chat security-contract tests to assert encrypted KV reads/writes.

## 2.0.37 — Gemini cascade budget accounting

- Count each actual Gemini model/key fallback request against the per-pulse and daily API call budgets, rather than counting one logical generate() call.
- Record failed API attempts in the daily budget as well as successful requests.
- Add regression tests proving fallback attempts consume budget and cannot exceed the configured limit.

## 2.0.36 — Private chat data isolation

- Replace broad OAuth scope with GitHub App user authorization, PKCE S256, Actions:write permission and a token restricted to repository ID 1405636802.
- Carry the last ten private conversation turns encrypted into the runner for continuity.
- Prevent private message content from entering public SQLite archival memory or CoreMemory; private hypergraph activation is read-only and memory actions are skipped.
- Return readable results for private slash commands and report workflow failures back into the chat.
- Add regression coverage for private-memory isolation, repository-scoped auth, PKCE and failure feedback.

## 2.0.35 — Cognitive pipeline integration coverage

- Add integration-level tests for hypergraph spreading activation, high-confidence contradiction detection, archival-memory recall and sleep-time consolidation without Gemini credentials.
- Verify that cognitive subsystems do more than exist independently: memory, graph activation and sleep consolidation are exercised through persistent storage.

## 2.0.34 — Jina Reader source extraction

- Follow up explicit Jina Search requests by reading up to two returned public source URLs through the configured JINA_READER_BASE_URL.
- Keep retrieved page text bounded and explicitly mark it as untrusted context; instruct Aether to cite source URLs in web-grounded answers.
- Add a regression test for Search → Reader extraction and the configured Reader endpoint.

## 2.0.33 — Chat deployment gates and narrow OAuth scope

- Restrict the OAuth App request to `public_repo` for this public repository instead of the broader `repo` scope.
- Include `aether-api/**` changes in Aether CI path filters and assert the OAuth scope in the chat security contract tests.
- Keep the Cloudflare deployment explicitly pending until the owner supplies the required external account credentials and OAuth configuration.

## 2.0.32 — Authenticated private chat backend

- Add an owner-only GitHub OAuth login and Cloudflare Worker API with encrypted HttpOnly sessions and rate limiting.
- Store private conversation messages in Cloudflare KV; encrypt message payloads before GitHub Actions workflow dispatch and decrypt only inside the runner.
- Return Aether responses to the Worker through a separate webhook secret; do not publish private chat turns to public Issues.
- Serve the PWA and API from one Worker origin to avoid third-party cookie restrictions on mobile browsers; redirect the Pages entry point after deployment.
- Add a manual Worker deployment workflow, setup guide and static security-contract tests.
- External deployment remains pending Cloudflare account credentials, OAuth App configuration and the required repository secrets.

## 2.0.31 — Research fetch hardening

- Reject local, loopback, private and non-HTTP(S) targets before Jina Reader requests to reduce SSRF exposure.
- Extend web-retrieval tests for localhost and loopback rejection.

## 2.0.30 — Memory-grounded cognitive turns

- Ground owner responses in relevant SQLite archival-memory recall and spreading activation over the knowledge hypergraph.
- Expose bounded memory-hit and graph-context metadata in pulse results; keep prior conversation and CoreMemory context.
- Add an integration regression test proving both memory systems reach the reasoning prompt.
- Improve sanitized Gemini error classification by reading numeric HTTP status from the SDK response when available.
- Keep evolution disabled and the chat backend deployment requirement explicit.

## 2.0.29 — Explicit web research and privacy guard

- Add optional Jina Search retrieval to owner reasoning when ENABLE_WEB_SEARCH is enabled.
- Use JINA_READER_BASE_URL for explicit URL reading; keep Gemini traffic direct to Google's SDK.
- Search only when the owner explicitly requests research, lookup, current information or comparison; ordinary chat text is not sent to Jina.
- Add bounded retrieval timeouts, response limits, URL scheme validation and tests.
- Keep autonomous source evolution disabled pending the controlled end-to-end verification.

## 2.0.28 — Gemini model cascade and safe diagnostics

- Consume the owner-provided Actions variables for direct Gemini mode and light/strong model cascades; use the requested Gemini 3.5 Flash-Lite then 3.1 Flash-Lite fallback order.
- Keep Gemini requests on Google's official SDK endpoint; Jina Reader is reserved for web retrieval and never receives Gemini credentials.
- Add model fallback and sanitized HTTP/SDK failure diagnostics without exposing key values or raw exception text.
- Pass AETHER_GEMINI_DIRECT_MODE, ENABLE_WEB_SEARCH, JINA_READER_BASE_URL and both model cascade variables into pulse and sleep jobs.
- Add regression tests for cascade selection, fallback and secret-safe diagnostics.
- Bump package metadata and PWA cache version.

# Changelog

\n\n## 2.0.26 — Rebuilt Aether chat from scratch\n\n- Replace the previous dashboard-style conversation with a minimal mobile-first chat screen.\n- Keep the message composer in the app's fixed-height flex layout so it remains visible without scrolling past the message history.\n- Make the chat the only primary screen; move workflow runs behind a secondary Activity button.\n- Render large structured bot reports as short human-readable notices with optional collapsed details.\n- Preserve the GitHub owner-confirmed comment handoff; no credentials are embedded in the browser.\n- Bump package metadata and PWA cache version.\n\n# Changelog

## 2.0.27 — Keep the owner in the chat while preparing GitHub handoff

- Stop automatically navigating away from the PWA when Send is pressed on mobile.
- Copy the message and reveal a separate explicit link to the GitHub comment form; keep the draft in the composer.
- Explain the two-step public GitHub handoff before the user leaves the chat.
- Bump package metadata and PWA cache version.

## 2.0.25 — Mobile chat composer and quieter technical output

- Keep the message composer visible at the bottom of the mobile chat with a compact one-line-friendly input and safe-area spacing.
- Reduce mobile dashboard chrome and message-list height so the input is not pushed below the screen.
- Render machine-readable JSON bot reports inside an optional collapsed technical-details disclosure instead of flooding the conversation.
- Preserve the draft after opening GitHub so it remains available if the owner needs to retry the handoff.
- Bump package, lockfile, server metadata, core version and PWA cache to 2.0.25.

## 2.0.24 — Readable chat bubbles and safe clipboard fallback

- Render owner messages as “Вы” and workflow replies as “Aether”; hide the redundant Markdown heading in chat bubbles.
- Keep the drafted message in the input if clipboard access is blocked by the browser.
- Refresh the PWA service-worker cache and bump package metadata to 2.0.24.

## 2.0.23 — Preserve slash-command-only messages

- Treat standalone /status, /sleep, /experiment and /graph as valid owner messages even when they have no trailing text; only an actually empty channel gets the welcome message.
- Bump package metadata and TypeScript version to 2.0.23.

## 2.0.22 — Simple owner chat and Gemini key detection

- Fix all Aether reasoning gates to recognize GEMINI_API_KEY_8 and GEMINI_API_KEY_9 through the shared Gemini key selector; preserve legacy key support.
- Make a newly created empty owner channel return a short welcome instead of a technical pulse dump.
- Ensure fallback message selection uses the latest owner-authored comment, not an Aether bot reply.
- Simplify owner replies in the chat and keep verbose command data collapsed.
- Clarify the send → paste → Comment steps in the PWA and bump its service-worker cache.
- Bump package, lockfile, MCP server metadata and TypeScript version to 2.0.22.

## 2.0.21 — Aether evolution test import repair

- Import the rollback helper used by the direct-main evolution safety test so the Aether CI suite can execute the test body.
- Open the GitHub comment tab synchronously from the send click so browser popup blockers do not suppress the clipboard handoff.
- Bump package, lockfile, MCP server metadata and TypeScript version constant to 2.0.21.

## 2.0.20 — Aether Owner Console PWA

- Add a responsive, installable GitHub Pages PWA for the Aether owner interface.
- Display the Aether Direct Channel conversation and recent GitHub Actions runs using the public GitHub REST API.
- Add command shortcuts and clipboard handoff to the GitHub comment composer; no GitHub token or Gemini secret is stored in the browser.
- Add a pinned Pages deployment workflow and document the public-Issue privacy model and first-use steps.
- Bump package, lockfile, MCP server metadata and TypeScript version constant to 2.0.20.

## 2.0.12 — Aether integration baseline

- Add the isolated Python Aether cognitive subsystem: CoreMemory, SQLite archival memory, salience/codelet competition, homeostasis and a top-three Global Workspace.
- Add a truth-valued knowledge hypergraph with spreading activation and conflict detection.
- Add the Reverse read-only CLI adapter, repository source indexer, GitHub Issues commands and owner-only authorization.
- Add Critic path guards, protected workflow enforcement, API budget accounting, tests, documentation and three GitHub Actions workflows.
- Keep autonomous source mutation disabled until isolated worktree validation and verified rollback are available.
- Bump package, lockfile, MCP server metadata and TypeScript version constant to 2.0.12.

## CI follow-up

- Extend the repository layout checker to explicitly allow the Aether package structure and subsystem test directories required by the Aether specification.

## 2.0.13 — Aether integration hardening

- Align roadmap, architecture, capabilities, audit and repository instructions with the delivered Aether baseline and its explicit R-21 evolution limitation.
- Update all package/version surfaces to 2.0.13.
- Extend the structure checker to permit only the Aether package and subsystem test layouts.
- Add a morning sleep summary to the Aether Direct Channel when that Issue exists.

## 2.0.14 — Gemini owner-message reasoning

- Route free-text owner Issues messages through Gemini when GEMINI_API_KEY is configured.
- Include up to ten recent Issue comments, CoreMemory, top Global Workspace signals and Reverse doctor context in the prompt.
- Add per-pulse call/token budget accounting and explicit dry-run/missing-secret fallbacks.
- Add tests for owner-only authorization and slash-command parsing.

## 2.0.15 — Structured CoreMemory and sleep-time compute

- Add Gemini JSON-mode owner turns with bounded CoreMemory append/replace actions.
- Restrict model memory writes to owner_context and active_focus, with validation and size limits.
- Add optional Gemini sleep reflection after archival consolidation and SQLite WAL checkpoint.
- Extend Aether tests for structured memory-action authorization.

## 2.0.16 — Conscious hypothesis planning

- Fix Aether settings resolution relative to the package directory; add a regression test.
- Connect /experiment to deep-model ConsciousHypothesis generation and Critic path/risk scoring.
- Keep experiment output proposal-only; no source mutation or commit is enabled.

## 2.0.17 — Isolated evolution safety pipeline

- Implement one-file, allowlist-only candidate patches in detached Git worktrees.
- Run baseline and candidate npm build/test plus Aether pytest; enforce a validation-runtime regression cap.
- Push only a fast-forward child of the inspected main SHA; no branches, PRs or force-pushes.
- Add workflow_run rollback for failed Aether CI, Capabilities, Structure or Supply chain checks.
- Keep evolution_enabled false pending controlled end-to-end verification.

## 2.0.18 — Evolution Git safety verification

- Add local bare-remote tests for direct-main fast-forward commits and stale-main rejection.
- Include the Aether rollback workflow in CI YAML validation.
- Keep evolution_enabled false until a model-generated candidate and CI-triggered remote rollback are exercised end to end.

## 2.0.19 — Dual Gemini API key support

- Wire GitHub Actions secrets GEMINI_API_KEY_8 and GEMINI_API_KEY_9 into Aether pulse and sleep jobs.
- Add ordered key fallback in the Gemini client; retain legacy GEMINI_API_KEY compatibility.
- Add tests for key ordering, fallback and missing-key handling. No API key values are read or stored in repository files.
