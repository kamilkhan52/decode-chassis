# EXP21: an attention-only chassis beside HGX B300 (Plan G1)

Preregistered 2026-12-06 03:10 PT (Claude research session) before any split-decode result was computed. Inputs are
frozen at `eddc804`: the EXP01/EXP03 GPU fit (`results/EXP01/fit.json`, `results/EXP03/*.json`), chassis inputs v3
(`data/chassis_inputs_v3.yaml`) and the workloads in `data/workloads.yaml`. The only number seen before writing this note
is the B300 step-time breakdown of part 1, which is descriptive (attention is 29–62 % of the modeled step).

## Question

Kamil (2026-12-05) asked whether running only part of decode on the chassis, next to the GPU, helps. Does one HGX B300
plus N attention-only chassis deliver more decode tokens per four-year dollar than the HGX B300 alone, at the same
per-user speed? In this split, B300 keeps the projections, dense layers and experts. The chassis holds the KV cache and
runs decode attention only. The reverse split (experts on the chassis) is bounded for completeness.

## Prior

Grouped-query attention (Qwen3-235B, Llama-3.1-70B) does little compute per KV byte and should favour a cheap memory
chassis. DeepSeek's latent attention (MLA) in its absorbed form is compute-bound on the GPU (more so with MTP's verified
tokens), so a low-FLOP chassis should not help there. V3.2's sparse attention reads only 2k latent rows but scores every
cached token with the indexer, which puts it in between. Expected: a gain of ≥ 1.1× for at least one GQA workload,
below 1.0× for DeepSeek-R1.

## Method

**Part 1: bound the gain.** For each workload (DeepSeek-R1 8k/1k FP4, DeepSeek-V3.2 32k and 128k FP4, Qwen3-235B 8k
FP8, Llama-3.1-70B 8k FP8) at 20, 35 and 50 tok/s per user, report B300's best layout (`model/gpu_baseline.py`,
MTP allowed for DeepSeek) and split its step time into non-expert weights, experts, attention, communication, fixed
overheads and drafting. Also report HBM use (weights against KV) and whether the batch is KV-capacity-limited. The
attention share caps the step-time gain at a fixed batch (Amdahl). Lifting the KV capacity limit is the other gain.

**Part 2: model the split** (`model/split_decode.py`).
- *GPU side.* The step time is the model's step minus attention (including the MTP draft passes' attention). The best
  layout is chosen per batch. HBM holds weights only. The batch is capped by the per-user speed and by a cap of 4,096
  sequences per GPU for activations [estimate].
- *Chassis side.* Each chassis chip holds whole sequences. KV bytes and attention FLOPs per sequence use the same
  formulas as `model/gpu_step.py` (MLA in absorbed form; for DSA, the top-2k latent rows plus every token's index key).
  The time is max(bytes ÷ (bandwidth × 0.62), FLOPs ÷ (FP8 peak × η_attn)) plus a fixed time per layer. Chip capacity
  is checked at 90 % fill. Sequences per chip are fractional, so imbalance is ignored (favourable to the chassis).
- *MLA payload.* There are two options; the faster wins per case. (a) The GPU absorbs: it sends the absorbed query
  (128 heads × 576, BF16) and receives the latent output (128 × 512, BF16). (b) The chassis absorbs: it holds W_UK and
  W_UV in FP8 (16.8 M parameters per layer), reads them every step on every chip, and exchanges the pre-absorption query
  (128 × 192) and value output (128 × 128). The new latent row (576 B) and, for DSA, the index query (64 × 128 FP8)
  are also sent.
- *GQA payload.* The query (q heads × head dim, BF16) and the new K and V (FP8) go out. The attention output (BF16) comes
  back.
- *Network.* There are two crossings per layer. B300's eight ConnectX-8 NICs give 8 × 100 GB/s per direction [vendor
  spec] at an attained 0.8 [estimate]. Latency is 10 µs per crossing (5–20) [estimate]. The chassis gets max(8, N)
  800G ports in total, each costing $3,500 (2,500–5,000) [estimate: ConnectX-8 C8180 retail $2,031–2,768 (Newegg, SHI,
  2026-12) plus optics and a switch-port share] and drawing 40 W [estimate]. The chassis fabric must carry the ingress
  (chips × lanes × lane rate).
- *Timing.* With no overlap (conservative), the step time is GPU dense time + network + chassis attention. With
  ping-pong (two micro-batches, as in MegaScale-Infer and Step-3), it is 2 × max(GPU(B/2), network(B/2) +
  chassis(B/2)), so every fixed cost is paid twice. The serving stack would pick the better of the two.
- *Chassis designs.* The v3 design grid (`model/chassis.py design_space`, mid prices, smallest lane option that carries
  the ingress) is used. For each workload, the best design and N ∈ {1, 2, 3, 4, 6, 8, 12, 16} are chosen.

**Part 3: score.** Score tokens/s per four-year dollar (price + kW × $6,297) and per kW of B300 + N chassis, against
B300 alone, at 35 tok/s per user (primary), 20 and 50. Both sides use the same model (the shared-error convention).
There are three settings:
- **central:** chassis attention η = the fitted 0.318, 15 µs per layer, 10 µs per crossing, ping-pong allowed;
- **favourable:** 5 µs per layer, 5 µs per crossing;
- **adversarial:** no ping-pong, 53 µs per layer (the whole reference per-layer overhead), 20 µs per crossing, η_attn at
  EXP07's launch-day 0.162. B300 alone also gets an attention efficiency raised until its DeepSeek-R1 8k throughput at
  35 tok/s matches the measured frontier ("the model's B300 error lives entirely in attention").

**Reverse split (bound only).** For B300 with expert time zero and expert weights out of HBM (more room for KV), the
chassis must stream the experts touched each step. Its cost is charged at the cheapest $ per GB/s in the v3 grid. This
gives an upper bound on the reverse-split ratio.

## What would support or refute

- **Supports a role** (add `role` to the design language, G4): central ratio ≥ 1.10× per four-year dollar at 35 tok/s for
  at least one workload, and ≥ 1.0× for that workload in the adversarial setting.
- **Conditional:** central ≥ 1.10× but adversarial < 1.0×. The role enters the search only as a held-out variant.
- **Refutes:** central < 1.10× for every workload. Attention-only offload is then dropped from the design language.
- The reverse split is pursued only if its upper bound exceeds 1.10× somewhere.

## Deviations and failures

(Filled in after the run.)
