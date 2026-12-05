#!/bin/bash
# Mirror the Slides deck sources (vault slides_deck/project and figs) into the repo folder .deck_pub/, because the
# Artifact tool publishes only from the working directory or the scratchpad. The vault copy stays the source of truth:
# edit there, run this, then publish with root=/Users/kamil/decode-chassis/.deck_pub (same relative paths).
set -eu
SRC=/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck
DST=/Users/kamil/decode-chassis/.deck_pub
mkdir -p "$DST"
rsync -a --delete "$SRC/project/" "$DST/project/"
rsync -a --delete --include='*.png' --include='assets.json' --exclude='*' "$SRC/figs/" "$DST/figs/"
echo "synced to $DST"
