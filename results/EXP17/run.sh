#!/bin/bash
# EXP17: EXP13/EXP15 method with Qwen3-235B-A22B FP8 on four traces; reruns reuse finished runs.
cd ~/decode-chassis
export EXP_DIR=EXP17 AISIM_MODEL=Qwen/Qwen3-235B-A22B-FP8 KV_BYTES=96256
for tr in bltraceA blcoder conv tool; do
  for T in results/EXP17/tables/gddr7_qwen3.json results/EXP17/tables/custom_qwen3.json; do
    python3 -B tools/exp13_replay.py goodput $T --trace $tr --mean --c0 200
    python3 -B tools/exp13_replay.py goodput $T --trace $tr --c0 200
  done
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --mean --c0 256
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --c0 256
done
echo EXP17_DONE
