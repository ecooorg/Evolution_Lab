# Aether Owner Console

Static PWA on GitHub Pages. It reads public GitHub Issues and Actions, finds the open Issue titled Aether Direct Channel, and displays comments and recent workflow runs. Message sending copies the text and opens the authenticated GitHub comment composer; the owner pastes and submits. No GitHub token or Gemini key is stored in the browser. The service worker caches only the static app shell.

First use: open the Pages URL; create the prefilled Aether Direct Channel Issue while signed in as the repository owner; return to the PWA. Do not post secrets: Issues/comments in a public repository are public. GitHub REST unauthenticated rate limits apply; conversation needs internet.
