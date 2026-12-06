# EXP21: an attention-only chassis beside HGX B300 (Plan G1)

Preregistered 2026-12-06 02:32 PT (Claude research session, commit `c855cf9`) before any split-decode result was computed. Inputs are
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
  800G ports in total, through one switch. Each link costs a chassis NIC plus two switch ports and two cables:
  $3,331 / $4,501 / $8,268 (low / mid / high) [vendor listing and estimate: ConnectX-8 C8180 retail $2,031 / $2,281 /
  $2,768 (Newegg, SHI, 2026-12); switch port and cable from `data/chassis_inputs_v3.yaml` fabric]. Each link draws
  60 W (NIC, two switch ports, optics) [estimate]. The chassis fabric must carry the ingress (chips × lanes × 12.5 GB/s).
  (Amended before any run, after `c855cf9`: the port price was first written as a rounded $3,500. It now uses the repo's
  own switch-port and cable prices.)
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

## Result (2026-12-06, run at `c855cf9` + `model/split_decode.py`; results in `results/EXP21/`)

**Attention on the chassis: conditional (preregistered rule), and the gain disappears when the network is priced fairly.**
At 35 tok/s per user, (B300 + N attention chassis) ÷ B300 alone per four-year dollar, central setting [model,
`results/EXP21/summary.json`]:

| Workload | central | favourable | adversarial | network at GPU collective efficiency (post hoc) |
|---|---|---|---|---|
| DeepSeek-R1 8k | 0.96× | 1.01× | 0.22× | 0.39× |
| DeepSeek-V3.2 32k | 0.77× | 0.81× | 0.26× | 0.29× |
| DeepSeek-V3.2 128k | **1.29×** | 1.36× | 0.45× | 0.58× |
| Qwen3-235B 8k | 0.64× | 0.65× | 0.31× | 0.60× |
| Llama-3.1-70B 8k | 1.02× | 1.09× | 0.48× | 0.84× |

Only V3.2 at 128k clears 1.10× centrally (three 32-chip GDDR7 chassis, 2.98× B300's throughput); its adversarial value
is 0.45×, so by the preregistered rule the attention role enters the search only as a held-out variant. At 20 tok/s
Qwen3 (1.25×) and Llama (1.62×) also clear it, both where B300 is KV-capacity-limited or nearly so. The prior was
wrong in its mechanism: the gain comes from lifting B300's KV capacity limit, not from the attention type. The cost is
the network: two crossings per layer carry the query and output of every verified token (82 KB per token per layer for
MLA even with the absorption done on the chassis), which at DeepSeek-R1's chosen batch is 36 ms of transfer per step
on B300's eight 800G NICs. Per kW the attention split is below 1.0× everywhere except Llama at 20 tok/s.

**Part 1 (B300 step breakdown, 35 tok/s):** attention is 44 % (R1), 29 % (V3.2 32k), 36 % (V3.2 128k), 34 % (Qwen3) and
48 % (Llama) of the modeled step; fixed per-layer time is 19–37 % and collectives 7–19 %. Only V3.2 (both contexts)
and Llama at 20 tok/s are KV-capacity-limited [model, `results/EXP21/part1_breakdown.json`].

**Experts on the chassis (reverse split): the bound exceeded 1.10× (1.4–4.2× without network, 1.4–3.3× with it,
`results/EXP21/reverse_bound.json`), so it was modeled in full (deviation 2).** B300 keeps attention and its KV, the
non-expert weights run tensor-parallel (tp1 wins: each GPU holds a whole copy and needs no collectives); the routed
experts sit on one chassis. Ratios per four-year dollar at 35 tok/s [model, `results/EXP21/reverse_summary.json`]:

| Workload | central | favourable | adversarial | network at GPU collective efficiency |
|---|---|---|---|---|
| DeepSeek-R1 8k | **1.25×** | 1.26× | 0.76× | 1.15× |
| DeepSeek-V3.2 32k | **1.27×** | 1.29× | 0.80× | 1.02× |
| DeepSeek-V3.2 128k | 1.09× | 1.15× | 0.81× | 1.06× |
| Qwen3-235B 8k | **1.46×** | 1.49× | 0.64× | 1.41× |

Per kW the reverse split is 0.99–1.32× centrally. The best chassis is small: one box of 16–32 GDDR7 chips at 60–120
FLOP/B, $61–93k and 4–6 kW, against the $425k, 14 kW B300 [model]. The traffic per token is one FP8 dispatch and one BF16
combine of the hidden vector per MoE layer (~18 KB for DeepSeek), an order of magnitude below the attention split's.
This is the MegaScale-Infer / Step-3 split with the expert side on a memory chassis instead of GPUs. It too is
conditional: the adversarial setting (no ping-pong, 53 µs per layer, half the GEMM efficiency on the chassis, B300's
attention efficiency raised to match the measured frontier) puts it at 0.64–0.81×.

**Verdict.** Attention-only: conditional by the preregistered rule, and below 1.0× everywhere once the network has the
same efficiency as B300's own collectives, so it is not pursued as a searched role. Experts-only: ≥ 1.10× centrally on
three of four MoE workloads and robust to the network check, but < 1.0× adversarially; it becomes the next experiment
(EXP22: harden the reverse split) before it enters the design language.

## Deviations and failures

1. **Network efficiency sensitivity added post hoc.** The preregistered network used 0.8 of NIC bandwidth while B300's
   own all-to-all uses the fitted EXP01 link efficiency of 0.176 (which absorbs software overheads). Pricing a crossing
   to the chassis more cheaply than a crossing inside B300 would flatter both splits, so `central_neteq` (0.176 on the
   NICs) was added and is reported beside the preregistered settings.
2. **Reverse split modeled in full, not only bounded.** The preregistered bound was uninformative (it ignores the
   chassis's own time), and the note said the reverse split is "pursued" above 1.10×. `model/split_decode.py`
   `best_reverse` times it like the attention split (serial or ping-pong, network, fixed per-layer time, chassis capacity
   for all routed experts, busiest chip as in `model/gpu_step.py`). Adversarial for it also halves the chassis GEMM
   efficiency (0.227) [estimate].
3. A first reverse run was killed because a per-point Python loop made it ~20× too slow; the busiest-chip estimate was
   vectorised (test `test_vectorised_busiest_matches_gpu_step`) and the run repeated. No result was seen from the killed run
   except one case, which the rerun reproduced.
4. **Known optimism, not fixed here:** sequences and experts are spread evenly over chips (no imbalance); in the reverse
   split the MTP draft layer's experts stay on the GPU without their HBM being charged (~6 GB); tp1 on B300 leaves
   ~6 GB of HBM free for Qwen3 activations in the attention split. **Known pessimism:** the chassis is charged its full
   provisioned power; ping-pong pays every fixed cost twice and does not overlap the network with chassis compute.
