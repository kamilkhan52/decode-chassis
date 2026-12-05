#!/bin/bash
#SBATCH -J dc-mlasgl
#SBATCH --gres=gpu:1
#SBATCH --no-requeue
#SBATCH -c 4
#SBATCH --mem=40G
#SBATCH -t 00:15:00
#SBATCH -o /home/kamil/decode-chassis/exp07/sglang_%j.out
ROOT=/home/kamil/decode-chassis/exp07
. $ROOT/venv/bin/activate
export CUDA_HOME=/usr/local/cuda-12.4 PATH=$ROOT/cxxbin:/usr/local/cuda-12.4/bin:$PATH TRITON_CACHE_DIR=$ROOT/triton_cache
NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1 | tr " " "_"); python $ROOT/code/bench_sglang.py --out $ROOT/results/$NAME
