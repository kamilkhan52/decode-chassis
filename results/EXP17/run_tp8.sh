#!/bin/bash
# EXP17 post-hoc diagnostic: B300 decode with TP8 attention (no attention-DP imbalance), Qwen3-235B, all four traces.
cd ~/decode-chassis
export EXP_DIR=EXP17/tp8 AISIM_MODEL=Qwen/Qwen3-235B-A22B-FP8 KV_BYTES=96256 GPU_LAYOUT=tp8
mkdir -p results/EXP17/tp8
for tr in conv tool bltraceA blcoder; do
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --mean --c0 256
  python3 -B tools/exp13_replay.py goodput gpu --trace $tr --c0 256
done
echo TP8_DONE
