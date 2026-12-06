#!/bin/bash
# Stop the project: write PAUSE (no auto-resume) and end running agent sessions. The agent (claude/codex) under each
# run_worker.sh is terminated, so run_worker.sh still releases the deck lock and auto-checkpoints.
#   ops/stop_now.sh                 stop now
#   ops/stop_now.sh --at <epoch>    sleep until then, stop (cancel by deleting ops/state/STOP_AT)
ST=/Users/kamil/decode-chassis/ops/state
LOG=/Users/kamil/Library/Logs/decode-chassis/watchdog.log
if [ "${1:-}" = --at ]; then
  echo "$2" > "$ST/STOP_AT"
  while [ "$(date +%s)" -lt "$2" ]; do sleep 20; [ -f "$ST/STOP_AT" ] || exit 0; done
fi
[ -f "$ST/STOP_AT" ] || [ "${1:-}" != --at ] || exit 0
rm -f "$ST/STOP_AT"
echo "Paused by scheduled stop $(date '+%F %T %Z') (Kamil's request); no auto-resume." > "$ST/PAUSE"
killtree() { local p=$1 c; for c in $(pgrep -P "$p"); do killtree "$c"; done; kill -TERM "$p" 2>/dev/null; }
for pf in worker.pid deck_worker.pid; do
  [ -f "$ST/$pf" ] || continue
  for c in $(pgrep -P "$(cat "$ST/$pf")"); do killtree "$c"; done
done
echo "$(date '+%F %T') scheduled stop: PAUSE written, agent sessions terminated" >> "$LOG"
