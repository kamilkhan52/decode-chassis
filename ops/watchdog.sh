#!/bin/bash
# Decode-chassis autonomy watchdog. Run by launchd every 10 minutes and at login
# (~/Library/LaunchAgents/com.kamil.decodechassis.watchdog.plist).
# Two lanes, each with at most one worker session:
#   research lane: always one session making progress on the plan (Claude first, Codex fallback);
#   deck lane (Claude only): the one-time Slides-deck rebuild until ops/state/deck_rebuild_done exists, then a
#     whole-deck review after 04:00 and a change-only review after 16:00 Pacific every day (skipped if no
#     slide changed since the last review). Pause the deck lane: touch ops/state/DECK_PAUSE; pause only the
#     reviews: touch ops/state/DECK_REVIEW_PAUSE. Both lanes edit slides only under ops/deck_lock.sh.
#   - If a worker is alive and under its hard time cap: do nothing.
#   - If none is alive: choose a provider (Claude Opus 5.5 first; Codex gpt-6.2-sol only while
#     Claude is rate-limited or its sign-in is broken) and start a worker with run_worker.sh.
#   - Every run: rebuild the local deck if it is older than 20 h (pure script, no model needed).
# Kill switch: touch ~/decode-chassis/ops/state/PAUSE   (remove it to resume; or put "resume_at=<epoch>" in it).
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

# 1. local deck freshness (old HTML deck only, until the Slides rebuild replaces it)
deck="$VAULT_PROJ/deck/Decode_Chassis_Deck.html"
if [ ! -f "$ST/deck_rebuild_done" ] && { [ ! -f "$deck" ] || [ $(( now - $(stat -f %m "$deck") )) -gt 72000 ]; }; then
  /usr/bin/python3 -B "$REPO/tools/build_deck.py" >> "$LOG" 2>&1 && log "deck rebuilt by watchdog (stale >20h)"
fi

# Backup for ops/stop_now.sh --at: if its stop time has passed and the sleeper is gone, stop now.
if [ -f "$ST/STOP_AT" ] && [ "$now" -ge "$(cat "$ST/STOP_AT")" ]; then /bin/bash "$REPO/ops/stop_now.sh"; fi
# PAUSE may carry a line "resume_at=<epoch seconds>": the first run at or after that time removes it and continues.
if [ -f "$ST/PAUSE" ]; then
  ra=$(sed -n 's/^resume_at=\([0-9][0-9]*\).*/\1/p' "$ST/PAUSE" | head -1)
  if [ -n "$ra" ] && [ "$now" -ge "$ra" ]; then
    mv "$ST/PAUSE" "$ST/PAUSE.resumed_$now"; log "auto-resumed: PAUSE resume_at=$ra reached"
  else
    log "paused (ops/state/PAUSE present${ra:+; resumes at $(date -r "$ra" '+%F %T')})"; exit 0
  fi
fi
HARD_CAP=${HARD_CAP:-21600}   # 6 h per worker session

# returns 0 if the worker in pid file $1 is alive (and kills it past the hard cap)
alive() {
  local pf=$1 pid started age
  [ -f "$pf" ] || return 1
  pid=$(cat "$pf"); started=$(cat "${pf%.pid}.started" 2>/dev/null || echo $now)
  # guard against PID reuse after a reboot: the pid must still be our run_worker.sh
  if kill -0 "$pid" 2>/dev/null && ps -p "$pid" -o command= | grep -q "run_worker.sh"; then
    age=$(( now - started ))
    if [ $age -gt $HARD_CAP ]; then
      log "worker $pid ($pf) exceeded hard cap ($age s): terminating"
      killtree "$pid" TERM; sleep 20; killtree "$pid" KILL
      echo "$(date '+%F %T')	hard-cap-kill	$age" >> "$ST/sessions.tsv"
      rm -f "$pf"; return 1
    fi
    return 0
  fi
  rm -f "$pf"; return 1
}
# back-off after rapid failures: $1 fast-fail counter file, $2 last-end file
backing_off() {
  local fails last_end wait_s
  fails=$(cat "$1" 2>/dev/null || echo 0); last_end=$(cat "$2" 2>/dev/null || echo 0)
  [ "$fails" -gt 0 ] || return 1
  wait_s=$(( 600 * (1 << (fails > 4 ? 4 : fails - 1)) ))   # 10, 20, 40, 80, 160 min
  [ $(( now - last_end )) -lt $wait_s ]
}
claude_until=$(cat "$ST/claude_backoff_until" 2>/dev/null || echo 0)
codex_until=$(cat "$ST/codex_backoff_until" 2>/dev/null || echo 0)
# re-test Claude sign-in once every 6 h even when marked broken (Kamil may have renewed it)
if [ -f "$ST/claude_auth_broken" ] && [ $(( now - $(stat -f %m "$ST/claude_auth_broken") )) -gt 21600 ]; then
  rm -f "$ST/claude_auth_broken"; log "retrying Claude after auth-broken period"
fi
claude_ok() { [ ! -f "$ST/claude_auth_broken" ] && [ "$now" -ge "$claude_until" ]; }
# Kamil 2026-12-08: with ops/state/STOP_ON_CLAUDE_LIMIT present, the first Claude usage limit recorded after the
# flag was set stops the project (PAUSE, no auto-resume, no Codex fallback).
if [ -f "$ST/STOP_ON_CLAUDE_LIMIT" ] && [ "$now" -lt "$claude_until" ] \
   && [ "$(stat -f %m "$ST/claude_backoff_until")" -gt "$(stat -f %m "$ST/STOP_ON_CLAUDE_LIMIT")" ]; then
  /bin/bash "$REPO/ops/stop_now.sh"
  echo "Paused $(date '+%F %T %Z'): Claude usage limit reached (Kamil 12-08: stop at the weekly quota, do not resume when it returns)." > "$ST/PAUSE"
  rm -f "$ST/STOP_ON_CLAUDE_LIMIT"; log "stopped on Claude usage limit (STOP_ON_CLAUDE_LIMIT)"; exit 0
fi

# 2. research lane
research_lane() {
  alive "$ST/worker.pid" && return
  backing_off "$ST/consecutive_fast_fails" "$ST/last_end" && { log "research lane backing off after fast failures"; return; }
  local provider=""
  if claude_ok; then provider=claude
  elif [ -z "${NIGHT:-}" ] && [ "$now" -ge "$codex_until" ]; then provider=codex   # no Codex in nightly mode
  fi
  [ -z "$provider" ] && { log "both providers backing off; research lane waiting"; return; }
  log "starting research worker with provider=$provider"
  nohup /bin/bash "$REPO/ops/run_worker.sh" "$provider" research >> "$LOG" 2>&1 < /dev/null &
  echo $! > "$ST/worker.pid"; echo "$now" > "$ST/worker.started"; echo "$provider" > "$ST/worker.provider"
}

# 3. deck lane (Claude only: Codex cannot publish the claude.ai deck)
deck_lane() {
  [ -f "$ST/DECK_PAUSE" ] && { log "deck lane paused (DECK_PAUSE)"; return; }
  alive "$ST/deck_worker.pid" && return
  backing_off "$ST/deck_consecutive_fast_fails" "$ST/deck_last_end" && { log "deck lane backing off after fast failures"; return; }
  claude_ok || return
  local mode slot="" t04 t16 last cur full
  if [ ! -f "$ST/deck_rebuild_done" ]; then
    mode=deck_rebuild
  else
    [ -f "$ST/DECK_REVIEW_PAUSE" ] && return
    t04=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%F) 04:00:00" +%s)
    t16=$(date -j -f "%Y-%m-%d %H:%M:%S" "$(date +%F) 16:00:00" +%s)
    if [ "$now" -ge "$t16" ]; then slot=$t16; elif [ "$now" -ge "$t04" ]; then slot=$t04; else slot=$(( t16 - 86400 )); fi
    full=$t04
    if [ -n "${NIGHT:-}" ]; then   # nightly window: whole-deck review at the window start, change-only review 2 h before its end
      full=$(( NIGHT_END - 21600 )); slot=$full; [ "$now" -ge $(( NIGHT_END - 7200 )) ] && slot=$(( NIGHT_END - 7200 ))
    fi
    last=$(cat "$ST/deck_last_review_slot" 2>/dev/null || echo 0)
    [ "$slot" -le "$last" ] && return
    if [ "$slot" = "$full" ]; then mode=deck_review_full; else
      mode=deck_review_changes
      cur=$(/usr/bin/python3 -B "$REPO/tools/deck_text.py" --hash 2>/dev/null)
      if [ -n "$cur" ] && [ "$cur" = "$(cat "$ST/deck_reviewed_hash" 2>/dev/null)" ]; then
        echo "$slot" > "$ST/deck_last_review_slot"; log "change-only review skipped: no slide changed since the last review"; return
      fi
    fi
  fi
  log "starting deck worker: $mode"
  DECK_SLOT=$slot nohup /bin/bash "$REPO/ops/run_worker.sh" claude "$mode" >> "$LOG" 2>&1 < /dev/null &
  echo $! > "$ST/deck_worker.pid"; echo "$now" > "$ST/deck_worker.started"; echo "$mode" > "$ST/deck_worker.mode"
}

# Nightly window (Kamil 2026-12-10): with ops/state/NIGHTLY present, work only between start_h and end_h (23:00-05:00 PT),
# Claude only (no Codex fallback), and stop for the night after the second Claude 5-hour limit. ops/night_gate.py decides.
if [ -f "$ST/NIGHTLY" ]; then
  read -r gate gcount gtime <<< "$(/usr/bin/python3 -B "$REPO/ops/night_gate.py" 2>>"$LOG")"
  case "$gate" in
    run) NIGHT=1; export NIGHT_END=$gtime ;;
    outside|done)
      if alive "$ST/worker.pid" || alive "$ST/deck_worker.pid"; then
        log "nightly: $gate - ending running sessions"; /bin/bash "$REPO/ops/stop_now.sh" --no-pause
      fi
      if [ "$gate" = done ]; then msg="$gcount Claude limits reached tonight; next window $(date -r "$gtime" '+%F %T')"
      else msg="outside the window; next start $(date -r "$gcount" '+%F %T')"; fi
      log "nightly: $msg"; exit 0 ;;
    *) log "nightly: gate failed (${gate:-no output}); not starting work"; exit 0 ;;
  esac
fi
research_lane
deck_lane
exit 0
