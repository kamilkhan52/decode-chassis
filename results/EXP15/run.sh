#!/bin/bash
# EXP15: EXP13 Part B method on Bailian Trace A and Coder windows; reruns reuse finished runs.
cd ~/decode-chassis
export EXP_DIR=EXP15
for tr in bltraceA blcoder; do
  for T in results/EXP13/tables/gddr7_exp10_r1.json results/EXP13/tables/custom_v4_r1.json; do
    python3 -B tools/exp13_replay.py goodput $T --trace $tr --mean --c0 128
    python3 -B tools/exp13_replay.py goodput $T --trace $tr --c0 128
  done
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --mean --c0 256
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --c0 256
done
echo EXP15_DONE
