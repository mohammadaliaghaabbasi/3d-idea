#!/usr/bin/env bash
# Sync the unified Panodrome workspace + research logs to a PRIVATE GitHub repo.
# Credentials are never stored on disk; pass token via env var T or use SSH.
#
# Usage:
#   T="ghp_xxx" PRIVATE_REPO="https://github.com/mohammadaliaghaabbasi/panodrome-research.git" bash scripts/sync_private_github.sh
# Or with SSH:
#   PRIVATE_REPO="git@github.com:mohammadaliaghaabbasi/panodrome-research.git" bash scripts/sync_private_github.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PRIVATE_REPO="${PRIVATE_REPO:-}"

if [[ -z "$PRIVATE_REPO" ]]; then
  echo "Error: set PRIVATE_REPO to your private GitHub repository URL."
  exit 1
fi

cd "$ROOT"

if [[ -n "$(git status --porcelain)" ]]; then
  git add -A
  git commit -m "research: unified workspace & research log snapshot $(date -u +%Y-%m-%dT%H:%M:%SZ)"
fi

if [[ -n "${T:-}" && "$PRIVATE_REPO" == https://* ]]; then
  AUTH_HEADER="$(printf 'x-access-token:%s' "$T" | base64 -w0)"
  git -c "http.https://github.com/.extraheader=AUTHORIZATION: basic $AUTH_HEADER" push "$PRIVATE_REPO" HEAD:main
else
  git push "$PRIVATE_REPO" HEAD:main
fi

echo "Done: pushed HEAD to $PRIVATE_REPO"
