#!/bin/bash
#SBATCH -J exp75_bw
#SBATCH -p all
#SBATCH --exclude=smith-gpu1,smith-gpu2,chiu-gpu1,chiu-gpu2,barnes-gpu1,davenport-gpu1,engineering-gpu1
#SBATCH --exclusive
#SBATCH --no-requeue
#SBATCH -N 1
#SBATCH -t 02:00:00
#SBATCH -o /home/kamil/decode-chassis/exp75/job_%j.out
# EXP75 (preregistered experiments/EXP75_cpu_decode_bandwidth.md): streaming ceiling and llama.cpp decode on one exclusive
# DDR5 node. Every result is written as it finishes into exp75/out_<jobid>/; a rerun skips finished pieces.
set -u
E=/home/kamil/decode-chassis/exp75
O=$E/out_${SLURM_JOB_ID:-manual}
mkdir -p $O
B=$E/llama.cpp/build/bin
cd $E
{ hostname; date; lscpu; numactl --hardware 2>/dev/null; cat /proc/meminfo | head -5;
  cat /sys/devices/system/node/node*/meminfo | grep MemTotal;
  for d in /sys/devices/system/edac/mc/mc*/dimm*; do echo "$d $(cat $d/size 2>/dev/null) $(cat $d/dimm_mem_type 2>/dev/null) $(cat $d/dimm_label 2>/dev/null)"; done;
  ps -eo pid,user,rss,pcpu,comm --sort=-rss | head -8; } > $O/node.txt 2>&1
gcc -O3 -march=native -fopenmp -o $O/membw $E/exp75_membw.c 2>> $O/node.txt
# Streaming ceilings: one socket (32 threads, local memory) and the whole node (64 threads)
for rep in 1 2; do
  OMP_NUM_THREADS=32 OMP_PROC_BIND=close OMP_PLACES=cores numactl --cpunodebind=0 --membind=0 $O/membw 8 >> $O/membw_socket0.jsonl
  OMP_NUM_THREADS=64 OMP_PROC_BIND=spread OMP_PLACES=cores $O/membw 8 >> $O/membw_node.jsonl
done
run() {  # name model numactl-args threads extra
  local name=$1 model=$2 numa=$3 t=$4 extra=$5
  [ -s $O/$name.txt ] && grep -q "^|" $O/$name.txt && return
  numactl $numa $B/llama-batched-bench -m $E/models/$model -lm none -t $t -tb $t -c 20480 -b 2048 -ub 512 \
     -npp 512 -ntg 128 -npl 1,2,4,8,16,32 $extra > $O/$name.txt 2>&1
}
for rep in 1 2; do
  run dense_socket0_r$rep Qwen3-8B-Q8_0.gguf "--cpunodebind=0 --membind=0" 32 ""
  run moe_socket0_r$rep Qwen3-30B-A3B-Q8_0.gguf "--cpunodebind=0 --membind=0" 32 ""
  run dense_node_r$rep Qwen3-8B-Q8_0.gguf "--interleave=all" 64 "--numa distribute"
  run moe_node_r$rep Qwen3-30B-A3B-Q8_0.gguf "--interleave=all" 64 "--numa distribute"
done
date >> $O/node.txt
echo JOB_DONE > $O/DONE
