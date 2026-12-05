#!/bin/bash
# Launch once from a clean experiment state after reviewing the package brief.
set -euo pipefail
cd "$(dirname "$0")/../.."
run=results/EXP19
if [ -e "$run/identity.json" ] || [ -e "$run/openevolve" ]; then
  echo "EXP19 already started. Preserve the existing run and record a new stage before restarting." >&2
  exit 1
fi
export OE_HOURS=2 OE_MIGRATION=25
unset OE_ALLOW_CODEX
exec nice .venv-oe/bin/python -B -m search.run_search "$run" 240 \
  search/seeds/custom_dram_d2d.py \
  search/seeds/exp19/custom_dram_ceiling.py \
  search/seeds/exp14/gddr7_exp10_best.py \
  search/seeds/exp19/two_memory_survivor.py
