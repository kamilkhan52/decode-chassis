#!/bin/zsh
cd ~/decode-chassis
export OE_HOURS=3 OE_MIGRATION=25
unset OE_ALLOW_CODEX
nice .venv-oe/bin/python -m search.run_search results/EXP14 600 search/seeds/custom_dram_d2d.py \
  search/seeds/exp14/gddr7_exp10_best.py search/seeds/two_memory/gddr7_lpddr5x.py search/seeds/two_memory/custom_gddr7.py \
  > results/EXP14/run.log 2>&1
