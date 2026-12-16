# EXP75: decode on commodity memory, measured: what fraction of streaming bandwidth does decode reach? (Plan 6.1)

Status: **preregistered 2026-12-15 23:28 PT (Claude Opus 5.5, research lane; committed 23:29), before any measurement.**

## Why
Every chassis number rests on a memory efficiency η_mem (attained ÷ peak bandwidth while streaming weights and KV in decode):
0.62 in the reference setting, and EXP68 found that moving it from 0.62 to 0.76 is worth ×1.19 on the HBM3E design (17 % of its gap
to the B300, flagged there as an upper bound). The only measurements behind it are GPU ones (EXP16: H100 NVL whole-model decode at
23–32 % of spec at batch 1–16, software-limited). Plan item 6.1 asked for decode on commodity memory, which is what the original
hypothesis (many cheap chips on DDR5 / LPDDR) would use, and how it scales with batch. Two machines are available without money:
- **Mac mini M4 Pro** (LPDDR5X-8533, 256-bit, 273 GB/s spec [vendor spec]); llama.cpp with Metal (GPU) and CPU-only.
- **Cashew CPU node** (DDR4/DDR5 server, 64 cores; spec recorded from `lscpu` / `dmidecode` if readable), llama.cpp CPU, if a node
  can be had exclusively (shared nodes would contaminate bandwidth; if none is free within this session the Cashew arm is recorded
  as a blocker, not run shared).

## Method
1. **Streaming ceiling on the same machine, same run:** a read-dominated streaming benchmark (STREAM-like triad and a pure read
   sum, large arrays ≫ caches, all cores / threads); on the Mac also the Metal path via llama.cpp's own tensor copy is not used: the
   GPU ceiling is taken as the best of (a) a simple Metal read kernel if it builds quickly, else (b) the spec 273 GB/s.
2. **Decode:** llama.cpp at a pinned release, `llama-batched-bench` (or `llama-bench -n`) on a dense model (Qwen3-8B Q8_0 GGUF, public)
   at batch 1, 2, 4, 8, 16, 32 with a short prompt (512 tokens) and 128 generated tokens, three repeats, machine otherwise idle
   (no other heavy job; the deck lane may be rendering, noted).
3. **Bytes per step** = weight bytes read per step (GGUF tensor sizes, excluding the token-embedding table, which decode reads one
   row of) + KV bytes read per step at the mean context (from the model shape); attained bandwidth = bytes per step ÷ measured step
   time; efficiency = attained ÷ the streaming ceiling and ÷ the spec.

## What would support or refute
- The model's η_mem = 0.62 (of peak) is **supported** for commodity memory if batch-1 decode on the Metal path reaches 0.55–0.80 of
  spec; **optimistic** if below 0.55; **pessimistic** if above 0.80 (then EXP68's ×1.19 upper bound is plausible).
- Batch scaling: decode at batch 8 should keep ≥ 90 % of batch-1 attained weight bandwidth if decode stays memory-bound at the knee
  (the chassis model assumes this up to its roofline knee); a drop below 80 % says compute or software overhead binds earlier than the
  model's knee on this hardware (noted as a caveat, not a chassis result: the Mac GPU is not a chassis chip).
- This is one data point per memory type. It calibrates nothing automatically; any change to η_mem would need its own decision.

## Outputs
`tools/exp75_*.{sh,py}`, `results/EXP75/` (raw logs, `summary.json`). Mac: ≤ 1 CPU-h, no GPU-hours in the AGENTS.md sense (Mac
integrated GPU, not a datacentre GPU). Cashew: ≤ 4 CPU-h on one node, logged in the Compute Ledger. Disk: one ~9 GB model on the Mac,
deleted after the run.

## Results (16 Dec 04:30 PT, first repeat; job 869983 on chiu-gpu1 still running the second repeat)
Machine: 2× AMD EPYC 9334 (32 cores each), 386 GB DDR5 (24 × 16 GB, consistent with all 24 channels; DIMM speed not readable,
spec taken as DDR5-4800 = 460.8 GB/s per socket, 921.6 GB/s per node [vendor spec]). llama.cpp b13362 CPU, Q8_0 weights, f16 KV,
prompt 512, 128 generated tokens. Attained = (weight bytes + KV bytes per step) ÷ measured step time (`tools/exp75_analyze.py`,
written before results). [measured, `results/EXP75/summary.json`, figure `deck_figs/exp75_cpu_decode.py`]
- **Streaming ceiling:** read 290 GB/s on one socket (0.63 of spec), 578 GB/s on the node (0.63); triad 230 / 453 GB/s. The hardware
  plus a simple OpenMP read loop already sits at the model's reference efficiency 0.62.
- **Dense Qwen3-8B, one socket, batch 1:** 213 GB/s = **0.46 of spec**, 0.74 of the streaming ceiling (26.3 tokens/s, 38 ms per step).
  Both sockets: 249 GB/s = 0.27 of spec (0.43 of the node ceiling): llama.cpp's NUMA split adds almost nothing.
- **Batch scaling (dense, one socket):** attained bandwidth falls with batch: 0.46 → 0.40 → 0.33 → 0.25 → 0.16 → 0.10 of spec at batch
  1–32; batch 8 keeps **54 %** of batch-1 bandwidth (rule: ≥ 90 % memory-bound; < 80 % compute or software binds). On 32 Zen 4 cores
  the Q8_0 matrix work binds by batch 2–4, far below the chassis model's knee.
- **MoE Qwen3-30B-A3B, one socket:** 0.32 of spec at batch 1, 0.38 at batch 8 (more distinct experts per step amortise the routing
  overhead), 0.31 at 32 (expected distinct experts from uniform routing; real routing is skewed, so batch > 1 values are slightly high).

**Reading against the preregistered rule.** The rule was written for the Mac's batch-1 decode; applied to the one arm that ran, batch-1
dense decode reaches 0.46 of spec, below 0.55 → on this platform and software the model's 0.62 is **optimistic** for commodity memory.
Two qualifiers set the weight of this: (1) the streaming ceiling itself is 0.63 of spec, so the loss is split about evenly between the
memory system (0.63) and the decode software (0.74 of what the memory delivers); (2) a CPU running llama.cpp is not a chassis chip: a
chassis chip is sized for compute at the roofline knee, which these 32 cores are not (batch scaling fails at batch 2–4). As the
preregistration says, this calibrates nothing automatically; η_mem stays 0.62 (reference) and 0.76 (GPU-equal), and the result is
added as a stated downside next to EXP16 (H100, 0.23–0.32 of spec with vLLM at batch 1–16). Second repeat and the MoE two-socket runs
are collected by the next session; the reading changes only if the second repeat differs by more than 10 %.

**Second repeat (16 Dec 04:40, before the job's last run finished).** Batch-1 attained bandwidth: dense one socket 212.9 vs 213.4 GB/s
(−0.3 %), MoE one socket 152.7 vs 146.8 (+4 %), dense both sockets 259.8 vs 248.5 (+5 %); every other batch within a few per cent.
MoE both sockets (first repeat): 0.15 of spec at batch 1, rising to 0.25 at batch 16. Below the 10 % threshold: the reading stands.
Figure and `results/EXP75/summary.json` use the mean of the repeats present at 04:40; the last run (MoE both sockets, repeat 2) is
collected by the next session for completeness only.

**Last run collected (16 Dec 04:45, job 869983 finished).** MoE both sockets, repeat 2: batch 1 142.8 vs 137.7 GB/s (+4 %), every
batch within 2–4 % of repeat 1 (0.15 → 0.26 of spec at batch 1 → 16). `results/EXP75/summary.json` and the run files now hold every
run; the reading stands. The figure was not redrawn: its MoE two-socket line moves by under 2 % at the repeat mean.

## Deviations before any measurement (15 Dec 23:35–23:40)
- **Mac arm dropped:** the Mac disk had 2.1 GB free (7.4 GB after deleting 5.3 GB of git-ignored AISim run files), below the 8 GB rule;
  no model is downloaded to the Mac. One data point (DDR5 server) only.
- **Node:** AMD EPYC 9334 ×2 (Genoa, 12 DDR5 channels per socket, DDR5-4800 → 460.8 GB/s per socket, 921.6 GB/s per node [vendor spec,
  assuming all 24 channels populated; the job records EDAC DIMM data if readable]); Supermicro AS-1125HS-TNR.
- First job (869677) landed on chiu-gpu1 (a GPU node that also matched) and every llama.cpp run failed at once: b13362 removed
  `--no-mmap` (now `-lm none`). Its STREAM-like numbers (189 GB/s read on one socket) are not used: that node is not a pure CPU node.
  Resubmitted as 869681 with GPU nodes excluded and `-lm none`; nothing else changed.
- Analysis tool written before results: `tools/exp75_analyze.py` (byte accounting from the GGUF tensor sizes: Qwen3-8B Q8_0 8.04 GB
  read per step excluding the embedding table; Qwen3-30B-A3B Q8_0 1.34 GB non-expert + expected distinct experts).
- **16 Dec 04:18:** 869681 pending until ~10:18 PT; resubmitted as **869983** on chiu-gpu1, exclusive (same CPU, memory and script;
  GPU idle and unused; Decisions 16 Dec 04:18) and cancelled 869681. Nothing else changed.
