#!/usr/bin/env bash
set -euo pipefail

npm run format:check
node tests/check-structure.mjs
node tests/readiness-dashboard.mjs
python -m compileall -q aether tests/aether tests/reverse
# Ruff's F rule family is the complete Pyflakes-equivalent check, not only unused imports/locals.
# One-time exact-SHA acceptance gates are explicitly requested through the Aether CI commit message.
ruff check aether tests/aether tests/reverse --select F
pytest -q tests/aether tests/reverse
npm run size:check
