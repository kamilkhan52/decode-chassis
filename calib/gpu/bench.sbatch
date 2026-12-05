#!/bin/bash
#SBATCH -J dc-mlabench
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 01:30:00
#SBATCH -o /home/kamil/decode-chassis/exp07/bench_%j.out
# EXP07 part B. Submit with -p coe_gpu (H100 NVL) or -p all --exclude=smith-gpu1,smith-gpu2 (L40S / RTX 6000 Ada).
set -u
ROOT=/home/kamil/decode-chassis/exp07
. $ROOT/venv/bin/activate
export CUDA_HOME=/usr/local/cuda-12.4 PATH=/usr/local/cuda-12.4/bin:$PATH FLASHINFER_WORKSPACE_BASE=$ROOT/fi_cache
export TRITON_CACHE_DIR=$ROOT/triton_cache FLASH_MLA_COMMIT=$(cat $ROOT/flashmla_commit.txt 2>/dev/null)
nvidia-smi --query-gpu=name,memory.total,driver_version,clocks.max.sm,power.limit --format=csv
NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr ' ' '_')
python $ROOT/code/bench_mla.py --out $ROOT/results/$NAME ${QUICK:-}
echo "exit $? $(date)"
