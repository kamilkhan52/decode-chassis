#!/bin/bash
# Runs ONE worker session of the decode-chassis project with the given provider (claude | codex),
# then classifies how it ended so the watchdog can pick the next provider.
#   run_worker.sh <provider> [mode]
#   mode = research (default; the research lane) or deck_rebuild | deck_review_full | deck_review_changes
#   (the deck lane, Claude only; prompts in ops/deck_prompts/<mode>.md).
set -u
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/Users/kamil/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOME=/Users/kamil
provider=${1:-claude}
mode=${2:-research}
REPO=/Users/kamil/decode-chassis
ST=$REPO/ops/state
VAULT_PROJ=/Users/kamil/hermes-memories/20_Research/Decode_Chassis
LOGDIR=/Users/kamil/Library/Logs/decode-chassis
mkdir -p "$LOGDIR" "$ST"
ts=$(date +%Y%m%d-%H%M%S)
if [ "$mode" = research ]; then
  lane=research; PIDF=$ST/worker.pid; SESS=$ST/sessions.tsv; FF=$ST/consecutive_fast_fails; LASTEND=$ST/last_end
  PROMPT_FILE=$REPO/ops/resume_prompt.md; slog="$LOGDIR/session_${ts}_${provider}.log"
else
  lane=deck; PIDF=$ST/deck_worker.pid; SESS=$ST/deck_sessions.tsv; FF=$ST/deck_consecutive_fast_fails; LASTEND=$ST/deck_last_end
  PROMPT_FILE=$REPO/ops/deck_prompts/$mode.md; slog="$LOGDIR/deck_${ts}_${mode}.log"
fi
start=$(date +%s)
SESSION_CAP=${SESSION_CAP:-20400}   # 5 h 40 min; watchdog hard cap is 6 h
# Nightly window: end the session 5 min before the window closes (the watchdog ends it at the close anyway).
if [ -n "${NIGHT_END:-}" ]; then left=$(( NIGHT_END - start - 300 )); [ "$left" -lt "$SESSION_CAP" ] && SESSION_CAP=$(( left > 600 ? left : 600 )); fi
# Model: Opus 5.5 by default. A research session may hand the NEXT research session to Fable 5.2 (harder, novel or
# creative work) by writing "fable" into ops/state/next_model; it is used once and removed.
MODEL=claude-opus-5-5
if [ "$provider" = claude ] && [ "$lane" = research ] && grep -qi fable "$ST/next_model" 2>/dev/null; then
  MODEL=claude-fable-5-2; rm -f "$ST/next_model"
fi

# ---- session context handed to the agent ------------------------------------------------
deck="$VAULT_PROJ/deck/Decode_Chassis_Deck.html"
pub=$(cat "$ST/deck_published_at" 2>/dev/null || echo 0)
pub_age_h=$(( (start - pub) / 3600 ))
{
  echo "# Session context (written by ops/run_worker.sh — do not edit)"
  echo "- Session start: $(date '+%F %T %Z')   provider: $provider   lane: $lane   mode: $mode   model: $MODEL"
  [ -n "${NIGHT_END:-}" ] && echo "- Nightly window: this session is stopped at $(date -r "$NIGHT_END" '+%H:%M') (cap $(( SESSION_CAP / 60 )) min). Commit as you go; write RESUME HERE and the log before then."
  echo "- Hours since the deck artifact was last published: $pub_age_h (republish if >= 18)"
  echo "- Deck artifact URL: $(cat "$ST/deck_url" 2>/dev/null || echo 'not yet published')"
  if [ -f "$ST/deck_rebuild_done" ]; then echo "- Slides deck: rebuilt (Slides type); edit it only under ops/deck_lock.sh (who = $lane)"
  else echo "- Slides deck: one-time rebuild still in progress in the deck lane (see AGENTS.md, Deck)"; fi
  echo "- Deck edit lock: $(/bin/bash "$REPO/ops/deck_lock.sh" status)"
  [ -f "$ST/claude_auth_broken" ] && echo "- WARNING: Claude sign-in is failing (see STATUS blockers)."
  echo "- Last 8 sessions of this lane (start, provider, outcome, seconds):"
  tail -8 "$SESS" 2>/dev/null | sed 's/^/    /'
  echo "- Session log file: $slog"
} > "$ST/session_context_$lane.md"
[ "$lane" = research ] && cp "$ST/session_context_$lane.md" "$ST/session_context.md"

prompt="$(cat "$PROMPT_FILE")

$(cat "$ST/session_context_$lane.md")"

# ---- run the agent under a time cap -----------------------------------------------------
cd "$REPO"
# One-year token from `claude setup-token` (created 2026-12-04, kept outside the repo, mode 600).
TOKF=/Users/kamil/.config/decode-chassis/claude_oauth_token
[ -s "$TOKF" ] && export CLAUDE_CODE_OAUTH_TOKEN="$(cat "$TOKF")"
# Headless `claude -p` only offers the Artifact tool (deck publishing) under this entrypoint;
# without it ToolSearch finds no Artifact even with the token (tested 2026-12-05).
export CLAUDE_CODE_ENTRYPOINT=t3-code
export DECODE_CHASSIS_LANE=$lane
if [ "$provider" = claude ]; then
  perl -e 'alarm shift; exec @ARGV' "$SESSION_CAP" \
    claude --dangerously-skip-permissions -p "$prompt" --model "$MODEL" \
      --output-format stream-json --verbose > "$slog" 2>&1
  rc=$?
  tailtxt=$(tail -c 4000 "$slog")
else
  perl -e 'alarm shift; exec @ARGV' "$SESSION_CAP" \
    codex exec -m gpt-6.2-sol --dangerously-bypass-approvals-and-sandbox --skip-git-repo-check \
      -C "$REPO" "$prompt" > "$slog" 2>&1
  rc=$?
  tailtxt=$(tail -c 4000 "$slog")
fi
end=$(date +%s); dur=$(( end - start )); echo "$end" > "$LASTEND"

# ---- classify the ending ----------------------------------------------------------------
outcome=ok
lc=$(printf '%s' "$tailtxt" | tr 'A-Z' 'a-z')
errored=0
[ $rc -ne 0 ] && errored=1
if [ "$provider" = claude ]; then
  # the last stream-json line is the result event; trust its is_error flag, not free text
  res=$(grep '"type":"result"' "$slog" | tail -1)
  printf '%s' "$res" | grep -q '"is_error":true' && errored=1
  [ -z "$res" ] && errored=1
  [ -n "$res" ] && lc=$(printf '%s' "$res" | tr 'A-Z' 'a-z')
fi
if [ $errored -eq 0 ]; then :
elif printf '%s' "$lc" | grep -Eq "usage limit|hit your limit|limit reached|weekly limit|rate.limit|quota|too many requests|429"; then
  outcome=limit
  # try to read an epoch reset time ("...limit reached|1733356800"); else back off 60 min
  reset=$(printf '%s' "$tailtxt" | grep -Eo '\|[0-9]{10}' | tail -1 | tr -d '|')
  if [ -z "$reset" ] || [ "$reset" -le "$end" ]; then   # "resets 4:30am" / "try again at 8:21 AM" -> next such clock time
    reset=$(printf '%s' "$tailtxt" | /usr/bin/python3 -c '
import re, sys, datetime as dt
m = re.findall(r"(?:resets?|try again at)\s+(\d{1,2})(?::(\d{2}))?\s*([ap]m)", sys.stdin.read(), re.I)
if m:
    h, mi, ap = m[-1]; h = int(h) % 12 + (12 if ap.lower() == "pm" else 0)
    now = dt.datetime.now(); t = now.replace(hour=h, minute=int(mi or 0), second=0, microsecond=0)
    if t <= now: t += dt.timedelta(days=1)
    print(int(t.timestamp()))' 2>/dev/null)
    [ -z "$reset" ] || [ "$reset" -le "$end" ] && reset=$(( end + 3600 ))
  fi
  echo "$reset" > "$ST/${provider}_backoff_until"
elif printf '%s' "$lc" | grep -Eq "/login|please log in|not logged in|authentication|invalid api key|oauth token|401|unauthori[sz]ed|sign-in (has )?expired"; then
  outcome=auth
  [ "$provider" = claude ] && touch "$ST/claude_auth_broken"
  [ "$provider" = codex ] && echo $(( end + 7200 )) > "$ST/codex_backoff_until"
elif [ $rc -eq 142 ] || [ $rc -eq 14 ]; then
  outcome=timecap
fi

if [ "$outcome" = ok ] || [ "$outcome" = timecap ]; then
  if [ $dur -lt 180 ]; then
    outcome="fastfail(rc=$rc)"
    echo $(( $(cat "$FF" 2>/dev/null || echo 0) + 1 )) > "$FF"
  else
    echo 0 > "$FF"
    [ "$provider" = claude ] && rm -f "$ST/claude_auth_broken"
  fi
fi
printf '%s\t%s\t%s\t%s\t%s\n' "$(date -r "$start" '+%F %T')" "$provider" "$outcome" "$dur" "$mode$([ "${MODEL:-}" = claude-fable-5-2 ] && echo +fable)" >> "$SESS"
echo "$(date '+%F %T') worker $provider ($mode) ended: $outcome after ${dur}s (rc=$rc) log=$slog"
# A finished review marks its slot done and records the fingerprint of the deck it left behind.
if [ "$lane" = deck ] && [ "$mode" != deck_rebuild ] && { [ "$outcome" = ok ] || [ "$outcome" = timecap ]; }; then
  [ -n "${DECK_SLOT:-}" ] && echo "$DECK_SLOT" > "$ST/deck_last_review_slot"
  /usr/bin/python3 -B "$REPO/tools/deck_text.py" --hash > "$ST/deck_reviewed_hash" 2>/dev/null
fi
# Safety net: a session that died holding the deck lock releases it.
/bin/bash "$REPO/ops/deck_lock.sh" release "$lane" >/dev/null 2>&1

# Safety net: commit whatever the session left uncommitted in our own paths.
/bin/bash "$REPO/ops/checkpoint.sh" "auto-checkpoint after $provider session ($outcome)" >/dev/null 2>&1 || true
rm -f "$PIDF"
# Start the next session right away instead of waiting for the next 10-minute tick
# (only after a normal ending; failures wait for the watchdog's back-off logic).
if [ "$outcome" = ok ] || [ "$outcome" = timecap ]; then
  sleep 30; /bin/bash "$REPO/ops/watchdog.sh"
fi
