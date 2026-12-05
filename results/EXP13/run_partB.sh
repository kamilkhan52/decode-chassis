#!/bin/bash
# EXP13 part B, GDDR7 chassis (EXP10 best GDDR7) vs B300; reruns reuse finished runs.
cd ~/decode-chassis
T=results/EXP13/tables/gddr7_exp10_r1.json
for tr in conv tool; do
  python3 -B tools/exp13_replay.py goodput $T --trace $tr --mean --c0 85
  python3 -B tools/exp13_replay.py goodput $T --trace $tr --c0 85
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --mean --c0 128
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --c0 128
done
echo PARTB_DONE
