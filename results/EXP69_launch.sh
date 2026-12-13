#!/bin/bash
# EXP69 stage 1 launch (preregistered experiments/EXP69_speculation_aware_search.md): OpenEvolve on the v5.7 design language
# with the v5.8 speculation objective, detached in tmux. Launch once. OE_HOURS: set so the run ends by 04:30 PT (default 1.5).
set -euo pipefail
cd "$(dirname "$0")/.."
run=results/EXP69/run
if [ -e "$run/identity.json" ] || [ -e "$run/openevolve" ]; then
  echo "EXP69 already started. Preserve the run; register a new stage before restarting." >&2
  exit 1
fi
mkdir -p "$run"
seeds=$(ls search/seeds/exp69/*.py | sort | tr '\n' ' ')
# The settings go inside the tmux command: a session started from an already running tmux server does not inherit this
# shell's exports (the first launch at 01:41 ran with the v5.7 objective for that reason; kept in run_fault_0141).
env="env -u OE_ALLOW_CODEX OE_HOURS=${OE_HOURS:-1.5} OE_MIGRATION=25 DC_OBJECTIVE=spec69 OE_SYSTEM_EXTRA=search/prompts/exp69_extra.txt OE_FEATURES=family_bin:8,cap_per_bw_bin:4,flop_per_byte_bin:4"
tmux new-session -d -s exp69 "$env nice .venv-oe/bin/python -B -m search.run_search $run ${OE_ITERS:-200} $seeds > $run/run.log 2>&1"
echo "started tmux session exp69 with seeds: $seeds"
