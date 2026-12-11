#!/bin/bash
# Commit + push the project's own paths only: the code repo (all of it) and the vault project folder.
# Usage: ops/checkpoint.sh "message"
set -u
export PATH="/opt/homebrew/bin:/Users/kamil/.local/bin:/usr/local/bin:/usr/bin:/bin"
msg=${1:-"decode-chassis checkpoint"}
REPO=/Users/kamil/decode-chassis
VAULT=/Users/kamil/hermes-memories
PROJ=20_Research/Decode_Chassis
# The session may name its own model (a Fable session sets CHECKPOINT_TRAILER); default Opus 5.5.
TRAILER=${CHECKPOINT_TRAILER:-"Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"}
cd "$REPO" && git add -A && { git diff --cached --quiet || git commit -q -m "$msg" -m "$TRAILER"; }
if git remote get-url origin >/dev/null 2>&1; then git push -q origin HEAD 2>&1 | tail -2; fi
cd "$VAULT" || exit 1
git add -- "$PROJ" 2>/dev/null
for f in 00_Atlas/Research_Projects_MOC.md; do git diff --quiet -- "$f" 2>/dev/null || git add -- "$f"; done
if ! git diff --cached --quiet -- "$PROJ" 00_Atlas/Research_Projects_MOC.md; then
  git commit -q -m "Decode chassis: $msg" -m "$TRAILER" -- "$PROJ" 00_Atlas/Research_Projects_MOC.md
fi
git pull -q --no-rebase --no-edit 2>&1 | tail -3
git push -q 2>&1 | tail -2
exit 0
