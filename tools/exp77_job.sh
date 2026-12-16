#!/bin/bash
#SBATCH -J exp77_vllmcpu
#SBATCH -p all
#SBATCH --exclusive
#SBATCH --no-requeue
#SBATCH -N 1
#SBATCH -t 03:00:00
#SBATCH -o /home/kamil/decode-chassis/exp77/job_%j.out
# EXP77 (preregistered experiments/EXP77_cpu_serving_engine_split.md): vLLM 0.29.0 CPU backend (prebuilt wheel, manylinux_2_34),
# Qwen3-8B BF16, one socket pinned, batch 1/2/4/8, prompt 512, output 128, three repeats. Submit with
#   sbatch -w chiu-gpu1 --exclude=smith-gpu1,smith-gpu2 tools/exp77_job.sh   (same node as EXP75; GPU unused)
# Every result is written as it finishes into exp77/out/; a rerun skips finished pieces.
set -u
E=/home/kamil/decode-chassis/exp77
O=$E/out_${EXP77_MODE:-eager}
mkdir -p $O
. /home/kamil/decode-chassis/exp77_venv/bin/activate
# conda-forge gxx + libgomp toolchain (compute nodes have no g++; torch Inductor needs one): built by exp77/tc.sh
TC=/home/kamil/decode-chassis/exp77/tc
export CXX=$TC/bin/x86_64-conda-linux-gnu-g++ PATH=$TC/bin:$PATH LD_LIBRARY_PATH=$TC/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export VLLM_TARGET_DEVICE=cpu CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1
{ hostname; date; lscpu | head -20; numactl --hardware; } > $O/machine_${SLURM_JOB_ID:-manual}.txt 2>&1
# streaming ceiling re-check with EXP75's binary (socket 0, 32 threads)
if [ ! -s $O/membw_socket0.jsonl ]; then
  OMP_NUM_THREADS=32 OMP_PROC_BIND=close OMP_PLACES=cores numactl --cpunodebind=0 --membind=0 \
    /home/kamil/decode-chassis/exp75/out_869983/membw 8 > $O/membw_socket0.jsonl 2>&1
fi
grep -q DL_DONE $E/dl.log || { echo "model download not finished"; exit 1; }
# vLLM CPU: bind the OpenMP threads to socket-0 cores; KV space small (batch <= 8, 640 tokens)
CORES=$(numactl --hardware | awk '/node 0 cpus:/{print $4"-"$(3+32)}')
export VLLM_CPU_OMP_THREADS_BIND=${CORES} VLLM_CPU_KVCACHE_SPACE=8
for rep in 1 2 3; do for bs in 1 2 4 8; do
  f=$O/lat_bs${bs}_r${rep}.json
  [ -s $f ] && continue
  numactl --cpunodebind=0 --membind=0 vllm bench latency --model $E/models/Qwen3-8B --dtype bfloat16 ${EXP77_FLAGS:---enforce-eager} \
    --input-len 512 --output-len 128 --batch-size $bs --num-iters-warmup 1 --num-iters 3 \
    --max-model-len 1024 --output-json $f.tmp > $O/lat_bs${bs}_r${rep}.log 2>&1 && mv $f.tmp $f
  # prefill-only time at the same batch, to subtract (output 1)
  g=$O/pre_bs${bs}_r${rep}.json
  [ -s $g ] || { numactl --cpunodebind=0 --membind=0 vllm bench latency --model $E/models/Qwen3-8B --dtype bfloat16 ${EXP77_FLAGS:---enforce-eager} \
    --input-len 512 --output-len 1 --batch-size $bs --num-iters-warmup 1 --num-iters 3 \
    --max-model-len 1024 --output-json $g.tmp > $O/pre_bs${bs}_r${rep}.log 2>&1 && mv $g.tmp $g; }
done; done
date > $O/ALL_DONE
