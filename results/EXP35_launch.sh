#!/bin/bash
# EXP35 (G5) launch: OpenEvolve run plus the AISim hook watcher, both detached in tmux. Launch once.
set -euo pipefail
cd "$(dirname "$0")/.."
run=results/EXP35
if [ -e "$run/identity.json" ] || [ -e "$run/openevolve" ]; then
  echo "EXP35 already started. Preserve the run; register a new stage before restarting." >&2
  exit 1
fi
mkdir -p "$run"
export OE_HOURS=3 OE_MIGRATION=25
unset OE_ALLOW_CODEX
tmux new-session -d -s exp35 "nice .venv-oe/bin/python -B -m search.run_search $run 300 \
  search/seeds/g5/a_gddr7_leader.py search/seeds/g5/b_custom_1x2_40x16.py \
  search/seeds/g5/c_custom_1die_32x20.py search/seeds/g5/d_gddr7_lpddr5x.py > $run/run.log 2>&1"
tmux new-session -d -s exp35hook "nice python3 -B tools/g5_hook_watch.py $run --per-family 2 --poll 120 > $run/hook_watch.log 2>&1"
echo "started tmux sessions exp35 and exp35hook"
