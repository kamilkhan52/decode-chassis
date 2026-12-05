#!/bin/bash
# Deck edit lock shared by the research lane and the deck lane, so two sessions never edit or publish
# the slide deck at the same time.
#   ops/deck_lock.sh acquire <who> [max_wait_s]   -> exit 0 when held, 1 if it could not be taken in time
#   ops/deck_lock.sh release <who>
#   ops/deck_lock.sh status
# A lock older than 3 h is treated as stale (its session died) and broken.
set -u
ST=/Users/kamil/decode-chassis/ops/state
L=$ST/deck_edit.lock
cmd=${1:-status}; who=${2:-unknown}; max_wait=${3:-1800}
case "$cmd" in
  acquire)
    waited=0
    while ! mkdir "$L" 2>/dev/null; do
      age=$(( $(date +%s) - $(stat -f %m "$L" 2>/dev/null || date +%s) ))
      if [ "$age" -gt 10800 ]; then
        echo "breaking stale deck lock held by $(cat "$L/owner" 2>/dev/null) for ${age}s"; rm -rf "$L"; continue
      fi
      [ "$waited" -ge "$max_wait" ] && { echo "deck lock busy: $(cat "$L/owner" 2>/dev/null)"; exit 1; }
      sleep 30; waited=$(( waited + 30 ))
    done
    echo "$who $(date '+%F %T')" > "$L/owner"; echo "deck lock acquired by $who"; exit 0 ;;
  release)
    if [ -d "$L" ]; then
      owner=$(cut -d' ' -f1 "$L/owner" 2>/dev/null)
      if [ "$owner" = "$who" ] || [ "$who" = force ]; then rm -rf "$L"; echo "deck lock released"; else
        echo "deck lock is held by $owner, not $who; left alone"; exit 1; fi
    fi; exit 0 ;;
  status)
    [ -d "$L" ] && echo "held: $(cat "$L/owner" 2>/dev/null)" || echo "free"; exit 0 ;;
esac
