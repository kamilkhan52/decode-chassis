#!/bin/bash
#SBATCH -J dc-mlabench
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
#SBATCH -c 4
#SBATCH --mem=40G
#SBATCH -t 01:30:00
#SBATCH -o /home/kamil/decode-chassis/exp07/bench_%j.out
# EXP07 part B. Submit with -p coe_gpu (H100 NVL) or -p all --exclude=smith-gpu1,smith-gpu2 (L40S / RTX 6000 Ada).
set -u
ROOT=/home/kamil/decode-chassis/exp07
. $ROOT/venv/bin/activate
# GPU nodes have gcc (C) but no g++; FlashInfer JIT and nvcc get conda-forge g++ 11.4 (amendment, 2026-12-05 01:20).
export CUDA_HOME=/usr/local/cuda-12.4 PATH=$ROOT/cxxbin:/usr/local/cuda-12.4/bin:$PATH FLASHINFER_WORKSPACE_BASE=$ROOT/fi_cache
export NVCC_PREPEND_FLAGS="-ccbin $ROOT/cxxbin/g++"
export TRITON_CACHE_DIR=$ROOT/triton_cache FLASH_MLA_COMMIT=$(cat $ROOT/flashmla_commit.txt 2>/dev/null)
nvidia-smi --query-gpu=name,memory.total,driver_version,clocks.max.sm,power.limit --format=csv
NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
python $ROOT/code/bench_mla.py --out $ROOT/results/$NAME ${QUICK:-}
echo "exit $? $(date)"
