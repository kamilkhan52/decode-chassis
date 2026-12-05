#!/bin/zsh
cd ~/decode-chassis
export OE_HOURS=3 OE_MIGRATION=25
unset OE_ALLOW_CODEX
nice .venv-oe/bin/python -m search.run_search results/EXP10 600 > results/EXP10/run.log 2>&1
