#!/bin/bash
#SBATCH -J dc-vllmdec
#SBATCH -p coe_gpu
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 01:00:00
#SBATCH -o /home/kamil/decode-chassis/exp16/bench_%j.out
# EXP16 GPU job: whole-model decode step times on H100 NVL (both models; resumable).
set -eu
ROOT=/home/kamil/decode-chassis/exp16
. $ROOT/venv/bin/activate
export HF_HOME=$ROOT/hf HF_HUB_OFFLINE=1 VLLM_WORKER_MULTIPROC_METHOD=spawn
# GPU nodes have gcc but no g++; reuse EXP07's conda g++ in case a JIT path needs it.
export CUDA_HOME=/usr/local/cuda-12.4 PATH=/home/kamil/decode-chassis/exp07/cxxbin:/usr/local/cuda-12.4/bin:$PATH
cd $ROOT
nvidia-smi --query-gpu=name,power.limit,clocks.max.sm,memory.total --format=csv
if [ "${1:-}" = --profile ]; then
  python code/profile_decode.py Qwen/Qwen3-8B-FP8 "results/profile_${SLURM_JOB_ID}_dense"
  python code/profile_decode.py Qwen/Qwen3-30B-A3B-FP8 "results/profile_${SLURM_JOB_ID}_moe"
  exit
fi
if [ "$#" -gt 0 ]; then
  python code/bench_vllm_decode.py "$@"
  exit
fi
failed=0
for m in Qwen/Qwen3-8B-FP8 Qwen/Qwen3-30B-A3B-FP8; do
  python code/bench_vllm_decode.py "$m" results/decode.jsonl || { echo "FAILED $m"; failed=1; }
done
if [ "$failed" -ne 0 ]; then exit 1; fi
echo BENCH_DONE
