#!/bin/bash
# EXP44 launch (preregistered experiments/EXP44_search_v56_memory_per_chip.md, amendment 1-2): OpenEvolve on evaluator
# v5.7 plus the AISim hook in v5.7 mode, both detached in tmux. Launch once, at the start of a nightly session.
# OE_HOURS: set so the run ends before 04:50 PT (default 1.2 h).
set -euo pipefail
cd "$(dirname "$0")/.."
run=results/EXP44
if [ -e "$run/identity.json" ] || [ -e "$run/openevolve" ]; then
  echo "EXP44 already started. Preserve the run; register a new stage before restarting." >&2
  exit 1
fi
mkdir -p "$run"
export OE_HOURS=${OE_HOURS:-1.2} OE_MIGRATION=25
unset OE_ALLOW_CODEX
tmux new-session -d -s exp44 "nice .venv-oe/bin/python -B -m search.run_search $run 150 \
  search/seeds/v57/a_hbm3e.py search/seeds/v57/b_hbm4.py search/seeds/v57/c_gddr7_chiplets_32.py \
  search/seeds/v57/d_gddr7_chiplets_64.py search/seeds/v57/e_gddr7_leader.py > $run/run.log 2>&1"
tmux new-session -d -s exp44hook "HOOK_EVALUATOR=v5.7 python3 -B tools/g5_hook_watch.py $run --per-family 2 --poll 120 > $run/hook_watch.log 2>&1"
echo "started tmux sessions exp44 and exp44hook"
