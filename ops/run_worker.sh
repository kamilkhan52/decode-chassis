#!/bin/bash
# Runs ONE worker session of the decode-chassis project with the given provider (claude | codex),
# then classifies how it ended so the watchdog can pick the next provider.
set -u
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/Users/kamil/.local/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOME=/Users/kamil
provider=${1:-claude}
REPO=/Users/kamil/decode-chassis
ST=$REPO/ops/state
VAULT_PROJ=/Users/kamil/hermes-memories/20_Research/Decode_Chassis
LOGDIR=/Users/kamil/Library/Logs/decode-chassis
mkdir -p "$LOGDIR" "$ST"
ts=$(date +%Y%m%d-%H%M%S)
slog="$LOGDIR/session_${ts}_${provider}.log"
start=$(date +%s)
SESSION_CAP=${SESSION_CAP:-20400}   # 5 h 40 min; watchdog hard cap is 6 h

# ---- session context handed to the agent ------------------------------------------------
deck="$VAULT_PROJ/deck/Decode_Chassis_Deck.html"
pub=$(cat "$ST/deck_published_at" 2>/dev/null || echo 0)
pub_age_h=$(( (start - pub) / 3600 ))
{
  echo "# Session context (written by ops/run_worker.sh — do not edit)"
  echo "- Session start: $(date '+%F %T %Z')   provider: $provider"
  echo "- Hours since the deck artifact was last published: $pub_age_h (republish if >= 18)"
  echo "- Deck artifact URL: $(cat "$ST/deck_url" 2>/dev/null || echo 'not yet published')"
  [ -f "$ST/claude_auth_broken" ] && echo "- WARNING: Claude sign-in is failing (see STATUS blockers)."
  echo "- Last 8 sessions (start, provider, outcome, seconds):"
  tail -8 "$ST/sessions.tsv" 2>/dev/null | sed 's/^/    /'
  echo "- Session log file: $slog"
} > "$ST/session_context.md"

prompt="$(cat "$REPO/ops/resume_prompt.md")

$(cat "$ST/session_context.md")"

# ---- run the agent under a time cap -----------------------------------------------------
cd "$REPO"
# One-year token from `claude setup-token` (created 2026-12-04, kept outside the repo, mode 600).
TOKF=/Users/kamil/.config/decode-chassis/claude_oauth_token
[ -s "$TOKF" ] && export CLAUDE_CODE_OAUTH_TOKEN="$(cat "$TOKF")"
# Headless `claude -p` only offers the Artifact tool (deck publishing) under this entrypoint;
# without it ToolSearch finds no Artifact even with the token (tested 2026-12-05).
export CLAUDE_CODE_ENTRYPOINT=t3-code
if [ "$provider" = claude ]; then
  perl -e 'alarm shift; exec @ARGV' "$SESSION_CAP" \
    claude --dangerously-skip-permissions -p "$prompt" --model claude-opus-5-5 \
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
end=$(date +%s); dur=$(( end - start )); echo "$end" > "$ST/last_end"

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
  [ -z "$reset" ] || [ "$reset" -le "$end" ] && reset=$(( end + 3600 ))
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
    echo $(( $(cat "$ST/consecutive_fast_fails" 2>/dev/null || echo 0) + 1 )) > "$ST/consecutive_fast_fails"
  else
    echo 0 > "$ST/consecutive_fast_fails"
    [ "$provider" = claude ] && rm -f "$ST/claude_auth_broken"
  fi
fi
printf '%s\t%s\t%s\t%s\n' "$(date -r "$start" '+%F %T')" "$provider" "$outcome" "$dur" >> "$ST/sessions.tsv"
echo "$(date '+%F %T') worker $provider ended: $outcome after ${dur}s (rc=$rc) log=$slog"

# Safety net: commit whatever the session left uncommitted in our own paths.
/bin/bash "$REPO/ops/checkpoint.sh" "auto-checkpoint after $provider session ($outcome)" >/dev/null 2>&1 || true
rm -f "$ST/worker.pid"
# Start the next session right away instead of waiting for the next 10-minute tick
# (only after a normal ending; failures wait for the watchdog's back-off logic).
if [ "$outcome" = ok ] || [ "$outcome" = timecap ]; then
  sleep 30; /bin/bash "$REPO/ops/watchdog.sh"
fi
