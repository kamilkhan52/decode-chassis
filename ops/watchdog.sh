#!/bin/bash
# Decode-chassis autonomy watchdog. Run by launchd every 10 minutes and at login
# (~/Library/LaunchAgents/com.kamil.decodechassis.watchdog.plist).
# Job: make sure exactly one worker session is always making progress on the project.
#   - If a worker is alive and under its hard time cap: do nothing.
#   - If none is alive: choose a provider (Claude Opus 5.5 first; Codex gpt-6.2-sol only while
#     Claude is rate-limited or its sign-in is broken) and start a worker with run_worker.sh.
#   - Every run: rebuild the local deck if it is older than 20 h (pure script, no model needed).
# Kill switch: touch ~/decode-chassis/ops/state/PAUSE   (remove it to resume).
set -u
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/Users/kamil/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOME=/Users/kamil
REPO=/Users/kamil/decode-chassis
ST=$REPO/ops/state
LOG=/Users/kamil/Library/Logs/decode-chassis/watchdog.log
VAULT_PROJ=/Users/kamil/hermes-memories/20_Research/Decode_Chassis
mkdir -p "$ST" "$(dirname "$LOG")"
now=$(date +%s)
log() { echo "$(date '+%F %T') $*" >> "$LOG"; }
killtree() { local p=$1 sig=$2 c; for c in $(pgrep -P "$p"); do killtree "$c" "$sig"; done; kill -"$sig" "$p" 2>/dev/null; }

# single watchdog instance
if ! mkdir "$ST/watchdog.lock" 2>/dev/null; then
  # stale lock (older than 15 min) is removed
  if [ $(( now - $(stat -f %m "$ST/watchdog.lock" 2>/dev/null || echo $now) )) -gt 900 ]; then
    rmdir "$ST/watchdog.lock" 2>/dev/null; mkdir "$ST/watchdog.lock" 2>/dev/null || exit 0
  else exit 0; fi
fi
trap 'rmdir "$ST/watchdog.lock" 2>/dev/null' EXIT
echo "$now" > "$ST/watchdog_last_run"

# 1. local deck freshness (deterministic rebuild from the vault sources + STATUS.md)
deck="$VAULT_PROJ/deck/Decode_Chassis_Deck.html"
if [ ! -f "$deck" ] || [ $(( now - $(stat -f %m "$deck") )) -gt 72000 ]; then
  /usr/bin/python3 -B "$REPO/tools/build_deck.py" >> "$LOG" 2>&1 && log "deck rebuilt by watchdog (stale >20h)"
fi

[ -f "$ST/PAUSE" ] && { log "paused (ops/state/PAUSE present)"; exit 0; }

# 2. is a worker alive?
HARD_CAP=${HARD_CAP:-21600}   # 6 h per worker session
if [ -f "$ST/worker.pid" ]; then
  pid=$(cat "$ST/worker.pid"); started=$(cat "$ST/worker.started" 2>/dev/null || echo $now)
  # guard against PID reuse after a reboot: the pid must still be our run_worker.sh
  if kill -0 "$pid" 2>/dev/null && ps -p "$pid" -o command= | grep -q "run_worker.sh"; then
    age=$(( now - started ))
    if [ $age -gt $HARD_CAP ]; then
      log "worker $pid exceeded hard cap ($age s): terminating"
      killtree "$pid" TERM; sleep 20; killtree "$pid" KILL
      echo "$(date '+%F %T')	hard-cap-kill	$age" >> "$ST/sessions.tsv"
      rm -f "$ST/worker.pid"
    else
      exit 0
    fi
  else
    rm -f "$ST/worker.pid"
  fi
fi

# 3. back-off after rapid failures (avoid hammering when something is broken)
fails=$(cat "$ST/consecutive_fast_fails" 2>/dev/null || echo 0)
last_end=$(cat "$ST/last_end" 2>/dev/null || echo 0)
if [ "$fails" -gt 0 ]; then
  wait_s=$(( 600 * (1 << (fails > 4 ? 4 : fails - 1)) ))   # 10, 20, 40, 80, 160 min
  if [ $(( now - last_end )) -lt $wait_s ]; then log "backing off after $fails fast failures"; exit 0; fi
fi

# 4. choose provider
claude_until=$(cat "$ST/claude_backoff_until" 2>/dev/null || echo 0)
codex_until=$(cat "$ST/codex_backoff_until" 2>/dev/null || echo 0)
provider=""
if [ ! -f "$ST/claude_auth_broken" ] && [ "$now" -ge "$claude_until" ]; then provider=claude
elif [ "$now" -ge "$codex_until" ]; then provider=codex
fi
# re-test Claude sign-in once every 6 h even when marked broken (Kamil may have renewed it)
if [ -f "$ST/claude_auth_broken" ] && [ $(( now - $(stat -f %m "$ST/claude_auth_broken") )) -gt 21600 ]; then
  rm -f "$ST/claude_auth_broken"; provider=claude; log "retrying Claude after auth-broken period"
fi
[ -z "$provider" ] && { log "both providers backing off; waiting"; exit 0; }

log "starting worker with provider=$provider"
nohup /bin/bash "$REPO/ops/run_worker.sh" "$provider" >> "$LOG" 2>&1 < /dev/null &
echo $! > "$ST/worker.pid"; echo "$now" > "$ST/worker.started"; echo "$provider" > "$ST/worker.provider"
exit 0
