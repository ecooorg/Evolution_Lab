# Aether authenticated chat API

This Worker replaces the public GitHub-Issue message handoff with a same-origin, owner-authenticated chat. It serves the PWA assets and API from one `workers.dev` origin, so the encrypted HttpOnly session cookie is first-party on mobile browsers.

## Data flow

1. The owner signs in through a GitHub App. Only GitHub login `ecooorg` is accepted.
2. The Worker encrypts the OAuth access token into an eight-hour HttpOnly, Secure, SameSite=Lax cookie.
3. A chat message is stored in Cloudflare KV. The Worker encrypts the message with AES-256-GCM before passing it as a `workflow_dispatch` input.
4. The GitHub Actions runner decrypts the payload in memory/on its ephemeral filesystem, invokes Aether, and posts only the response to the Worker using a separate webhook secret.
5. The Worker stores the response in KV; the PWA polls the authenticated endpoint every five seconds.

Private chat turns are deliberately excluded from the repository's public SQLite archival memory and CoreMemory writes. Hypergraph activation is read-only for private turns. Only a generic completion marker and non-content homeostasis values are persisted to `main`; recent private conversation context is carried encrypted into the runner for continuity.

The message text is not placed in plaintext in the GitHub Actions dispatch payload or the public Issue channel. Each KV message record is also encrypted with AES-GCM before storage and decrypted only inside the Worker. Gemini receives the reasoning prompt. If web search is explicitly requested, the query is sent to Jina Search.

## One-time setup

The repository connection cannot create Cloudflare resources, GitHub Apps or repository secrets. Add these before deploying:

### GitHub repository Variables

- `AETHER_API_URL` — optional override for the Worker callback origin. Defaults to `https://aether-chat-api.ecooorg.workers.dev`.
- `AETHER_CHAT_URL` — optional override for the Pages redirect origin. Defaults to `https://aether-chat-api.ecooorg.workers.dev`.
- Existing Aether variables: `AETHER_GEMINI_DIRECT_MODE=true`, `ENABLE_WEB_SEARCH=true`, `JINA_READER_BASE_URL=https://r.jina.ai`, `MODEL_CASCADE_LIGHT=gemini-3.5-flash-lite,gemini-3.1-flash-lite`, `MODEL_CASCADE_STRONG=gemini-3.5-flash-lite,gemini-3.1-flash-lite`.

The deploy workflow discovers or creates the KV namespace and deploys the Worker on relevant pushes to `main` (manual `workflow_dispatch` remains available). The Pages workflow redirects to the default Worker origin automatically. Repository Variables are needed only when overriding that origin.

### GitHub repository Secrets

- `CLOUDFLARE_API_TOKEN` — Cloudflare API token with Workers Scripts:Edit and Workers KV Storage:Edit.
- `CLOUDFLARE_ACCOUNT_ID`.
- `APP_CLIENT_SECRET` — GitHub App Client Secret. The deploy workflow maps this restricted repository secret name to the Worker binding `GITHUB_APP_CLIENT_SECRET`.
- `APP_CLIENT_ID` — GitHub App Client ID, stored as a repository Secret because the organization policy blocks names containing `GITHUB`; the deploy workflow maps it to the Worker variable `GITHUB_APP_CLIENT_ID`.
- `SESSION_ENCRYPTION_KEY` — generate a high-entropy value, e.g. `openssl rand -base64 32`. Use the exact same value for the GitHub Actions secret and Worker secret.
- `AETHER_API_WEBHOOK_SECRET` — generate a separate high-entropy value, e.g. `openssl rand -hex 32`. It authenticates runner-to-Worker result delivery.

### GitHub App

After the first Worker deployment, copy its `workers.dev` URL and create a GitHub App with callback URL:

`https://<your-worker-host>/auth/callback`

Configure the GitHub App with repository permission **Actions: Read and write**, enable user authorization, and install it only on `ecooorg/Aether_Reverse`. Add its Client ID as repository Secret `APP_CLIENT_ID` and Client Secret as repository Secret `APP_CLIENT_SECRET`; the deploy workflow maps them to the Worker bindings. The Worker uses PKCE (`S256`) and includes repository ID `1405636802` in the token exchange, restricting the user access token to this repository. Only the `ecooorg` login is accepted.

## Deploy

Push a change to `aether-api/` or `aether-ui/` on `main`; the Worker deployment and Pages publication run automatically. The deployment creates/reuses the KV namespace, deploys the Worker/assets, configures server-side secrets and smoke-tests public PWA/config delivery plus unauthenticated API denial. Manual `workflow_dispatch` is also available.

If the first deployment ran before the GitHub App was configured, add the GitHub App Client ID/Secret and rerun the deployment workflow. Open the GitHub Pages URL; it redirects to the same-origin Worker-hosted private chat.

## Operational security

- Never place GitHub App, Gemini, webhook or encryption secrets in PWA files, Git commits or repository Variables.
- The API is owner-only and rate-limited to ten messages per minute.
- The Worker keeps at most the latest 100 messages in the UI and applies a 30-day KV TTL.
- The GitHub workflow accepts private chat dispatch only from the repository owner.
- The old public Issue channel is not a supported chat fallback. The PWA fails closed if the private Worker API is unavailable; messages are never copied to public Issues.
- Revoke the GitHub App authorization from GitHub settings if the session/device is lost. Access tokens expire after eight hours; sign in again after expiry.
