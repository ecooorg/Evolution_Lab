# Aether Owner Chat (PWA)

## Interface

- The default screen is a minimal mobile-first conversation.
- The message history occupies the flexible central area; the composer is fixed at the bottom of the viewport.
- Activity runs are secondary and opened separately.
- Structured bot reports are summarized in the chat; full details are optional.

## Preferred transport: authenticated private chat

The PWA entry point may redirect to the Cloudflare Worker-hosted PWA after `AETHER_CHAT_URL` is configured (defaulting to the deployed `aether-chat-api.ecooorg.workers.dev` origin). The Worker serves static assets and `/config.js` publicly before applying session checks; only `/api/*` routes require the owner session. The chat is same-origin, authenticates the repository owner through GitHub OAuth, and stores AES-GCM encrypted messages in a private Cloudflare KV namespace. The OAuth token is held only inside an encrypted HttpOnly session cookie. The browser never receives a GitHub token, Gemini key, webhook secret or encryption key.

Messages are encrypted with AES-GCM before being passed as GitHub Actions workflow inputs. The Actions runner decrypts them only for Aether reasoning and posts the response to the Worker using a separate webhook secret. The Worker API is owner-only and rate-limited. Gemini receives the reasoning prompt; Jina receives queries only when the owner explicitly asks for research.

## Legacy transport

There is no public-Issue fallback. If the Worker API is unavailable or misconfigured, the composer remains disabled and displays a connection error. Never route private chat messages through GitHub Issues.

## Deployment prerequisites

See [the authenticated API deployment guide](../aether-api/README.md). Cloudflare credentials, GitHub OAuth App credentials, SESSION_ENCRYPTION_KEY and AETHER_API_WEBHOOK_SECRET must be configured by the repository owner. The repository integration cannot create those external credentials or deploy to a Cloudflare account on the owner's behalf.

## Deployment

The Pages workflow deploys `aether-ui/` from `main`. The Worker deployment workflow serves the same assets at the Worker origin and updates `AETHER_CHAT_URL` so the Pages entry point redirects to the secure chat.
