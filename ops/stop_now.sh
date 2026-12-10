#!/bin/bash
# Stop the project: write PAUSE (no auto-resume) and end running agent sessions. The agent (claude/codex) under each
# run_worker.sh is terminated, so run_worker.sh still releases the deck lock and auto-checkpoints.
#   ops/stop_now.sh                 stop now
#   ops/stop_now.sh --no-pause      end running sessions only (the nightly window uses this)
#   ops/stop_now.sh --at <epoch>    sleep until then, stop (cancel by deleting ops/state/STOP_AT)
#   ops/stop_now.sh --schedule <minutes>   run the --at timer under launchd (survives the calling shell)
ST=/Users/kamil/decode-chassis/ops/state
LABEL=com.kamil.decodechassis.stopat
PLIST=/Users/kamil/Library/LaunchAgents/$LABEL.plist
if [ "${1:-}" = --schedule ]; then
  at=$(( $(date +%s) + $2 * 60 ))
  launchctl bootout gui/$(id -u)/$LABEL 2>/dev/null
  cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>/Users/kamil/decode-chassis/ops/stop_now.sh</string><string>--at</string><string>$at</string></array>
  <key>RunAtLoad</key><true/>
</dict></plist>
PL
  echo "$at" > "$ST/STOP_AT"
  launchctl bootstrap gui/$(id -u) "$PLIST" && echo "stop scheduled for $(date -r $at '+%F %T')"
  exit 0
fi
LOG=/Users/kamil/Library/Logs/decode-chassis/watchdog.log
if [ "${1:-}" = --at ]; then
  echo "$2" > "$ST/STOP_AT"
  while [ "$(date +%s)" -lt "$2" ]; do sleep 20; [ -f "$ST/STOP_AT" ] || exit 0; done
fi
[ -f "$ST/STOP_AT" ] || [ "${1:-}" != --at ] || exit 0
rm -f "$ST/STOP_AT"
if [ "${1:-}" = --no-pause ]; then what="sessions ended (no PAUSE: nightly window)"
else echo "Paused by scheduled stop $(date '+%F %T %Z') (Kamil's request); no auto-resume." > "$ST/PAUSE"; what="PAUSE written"; fi
# Remember the provider back-off state: a session ended by this stop must not count as a usage limit.
saved=$(cd "$ST" && for f in claude_backoff_until codex_backoff_until consecutive_fast_fails deck_consecutive_fast_fails; do echo "$f=$(cat $f 2>/dev/null)"; done)
killtree() { local p=$1 c; for c in $(pgrep -P "$p"); do killtree "$c"; done; kill -TERM "$p" 2>/dev/null; }
for pf in worker.pid deck_worker.pid; do
  [ -f "$ST/$pf" ] || continue
  for c in $(pgrep -P "$(cat "$ST/$pf")"); do killtree "$c"; done
done
sleep 15   # let run_worker.sh classify the ending, then undo any back-off it recorded
for kv in $saved; do f=${kv%%=*}; v=${kv#*=}; if [ -n "$v" ]; then echo "$v" > "$ST/$f"; else rm -f "$ST/$f"; fi; done
echo "$(date '+%F %T') scheduled stop: $what, agent sessions terminated, back-off state restored" >> "$LOG"
if [ "${1:-}" = --at ]; then rm -f "$PLIST"; launchctl bootout gui/$(id -u)/$LABEL 2>/dev/null; fi
