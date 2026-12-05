#!/bin/bash
cd ~/decode-chassis
T=results/EXP13/tables/custom_v4_r1.json
C0=$(python3 -c "import json;t=json.load(open('$T'));print(int(t['model_operating_point']['batch_per_replica']*t['replicas']))")
for tr in conv tool; do
  python3 -B tools/exp13_replay.py goodput $T --trace $tr --mean --c0 $C0
  python3 -B tools/exp13_replay.py goodput $T --trace $tr --c0 $C0
done
echo PARTB_DONE
