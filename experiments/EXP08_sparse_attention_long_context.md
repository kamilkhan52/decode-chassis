# EXP08: long-context decode with sparse attention (DeepSeek-V3.2), where capacity beyond bandwidth × time should pay

Preregistered 2026-12-05 01:22 PT (Claude Opus 5.5, session 6), before any case ran. Plan item 2.6 (sparse-read workloads).

## Why
Every comparison so far (EXP02–EXP06) is dense decode at 8k context: each resident byte is read every step, so useful
capacity ≈ bandwidth × time per token, and the comparison reduces to cost per unit of bandwidth, where HBM is hard to beat.
The project's hypothesis needs a workload where resident bytes are *not* all read every step. DeepSeek-V3.2's sparse
attention (DSA) is such a workload and is shipping: each layer's lightning indexer scores every cached token with a small
FP8 key (128 dims + one fp32 scale = 132 B per token per layer), then MLA attends only to the top 2,048 tokens
(`[vendor spec]` huggingface.co/deepseek-ai/DeepSeek-V3.2/raw/main/config.json: index_n_heads 64, index_head_dim 128,
index_topk 2048; cache format from the repository's inference/model.py). At 128k context a sequence keeps 5.7 GB resident
(61 layers × 708 B × 131,072 tokens, FP8) but reads about 1.1 GB per step, mostly index keys `[model]`. That is about 140 ms
of resident bytes per unit of read bandwidth, against the HGX B300's 2.1 TB ÷ 64 TB/s ≈ 33 ms. HBM runs out of capacity
first, so cheaper, larger memory (LPDDR5X, SOCAMM2, DDR5) should gain.

## Question
For DeepSeek-V3.2 at 32k, 64k and 128k input context (1k output) and 20 / 35 / 50 tok/s per user, what is the best
chassis's tokens/s per dollar (four-year cost) and throughput relative to HGX B300, and which memory wins?

## Method (fixed now)
* **Model change (made and tested before this note; no case run):** `model/arch.py` counts the index keys in KV capacity;
  `model/gpu_step.py` reads min(context, 2,048) tokens of latent KV plus every token's index key per step, and adds the
  indexer's 2 × 64 × 128 FLOPs per cached token per query to the attention FLOPs (run at the attention efficiency). Both
  sides use it. V3.2 uses V3's precision plan (FP4 experts, FP8 rest and KV) and MTP (α fitted in EXP03). Test:
  `tests/test_decode_step.py::test_dsa_kv_and_reads`. Not modelled: the indexer's own weights (~0.85B parameters,
  [estimate]), top-k selection cost, and any read-granularity loss from scattered 708-byte token reads.
* **GPU side:** no measured B300 run exists for V3.2, so it is model-only, raised by DeepSeek-R1's measured ÷ model factor
  at the same per-user speed (8k/1k, EXP06 data correction), the GPU-favourable rule used for every model-only case since
  EXP02. B300 price, power and four-year cost as EXP06.
* **Chassis side:** EXP06's v3 inputs and design grid (LPDDR5X, GDDR7, DDR5 RDIMM, SOCAMM2; up to 128 chips; 60–1,000 FLOP
  per byte), best design per case by tokens/s per dollar. This is the hand-design track's grid, as in EXP02–EXP06, not a
  discovery search.
* **Cases:** V3.2 FP4 × input context {32,768; 65,536; 131,072} × {20, 35, 50} tok/s per user × settings {GPU-equal
  overheads, reference}; plus DeepSeek-R1 (dense MLA) at 131,072 × 35 tok/s per user × both settings as the contrast. 20
  cases. Mean context during decode = input + 512.
* Each ratio is reported "as fitted" and "shared error" (Decisions 2026-12-05).

## What would support or refute
* **Supports the hypothesis (for this workload):** V3.2 at 128k, 35 tok/s per user, GPU-equal overheads, as fitted:
  chassis ÷ B300 ≥ 1.5× per dollar with ≥ 0.5× throughput, *and* the winning memory is not GDDR7 (capacity is what pays).
* **Refutes it for this workload:** < 1.0× per dollar at 128k in both settings as fitted.
* Between: conditional, as before. The 32k and 64k cases show where any crossover lies.

## Prior
At 128k the B300 is capacity-bound (model: batch ≈ 250 per server, about 16k tok/s at 35 tok/s per user). I expect the
chassis to reach 1.3–2.5× per dollar there with LPDDR5X or SOCAMM2, about parity at 32k, and DeepSeek-R1 at 128k (dense
MLA) to stay below parity because every token's latent KV is read each step.

## Budget
20 cases × about 5 min of one Mac core ≈ 2 CPU-hours, 2 niced workers (Part A of EXP07 holds the other 2). No GPU.

## Results (2026-12-05, session 6) `[model]` tools/run_exp08.py → results/EXP08/summary.json (20 cases, about 50 min on 2 Mac cores)
Chassis ÷ HGX B300, tokens/s per dollar of **purchase price** (throughput), as fitted; "shared" = shared-error reading.
**Correction (2026-12-05, session 7):** this line first said "four-year cost", but the runner ranks by purchase price (as
EXP02–EXP07's "per $"). Per dollar of four-year cost, V3.2 at 35 tok/s per user is 1.03× / 0.87× at 128k and 0.79× / 0.66×
at 64k (GPU-equal / reference; EXP09's DRAM-only column, same winning design).

| DeepSeek-V3.2, input context | 20 tok/s per user | **35 tok/s per user** | 50 tok/s per user |
|---|---|---|---|
| 32k, GPU-equal / reference | 1.20 (0.43) / 1.12 | **0.94 (0.49) / 0.82**; shared 1.45 | 0.70 (0.29) / 0.59 |
| 64k, GPU-equal / reference | 1.24 (0.45) / 1.17 | **1.08 (0.50) / 0.93**; shared 1.67 | 0.71 (0.33) / 0.59 |
| 128k, GPU-equal / reference | 1.35 (0.49) / 1.25 | **1.30 (0.47) / 1.10**; shared 2.01 | 0.86 (0.27) / 0.76 |
| *Contrast: DeepSeek-R1 (dense MLA), 128k* | | **1.82 (0.39) / 1.58**; shared 2.81 | |

B300 at 35 tok/s per user (model × DeepSeek-R1's 8k correction 1.55): V3.2 63.8k / 42.5k / 24.8k tok/s per server at
32k / 64k / 128k (capacity-bound at batch 976 / 496 / 250); R1 at 128k 3.9k tok/s (batch 72). **Every winning chassis
uses GDDR7**, mostly 32 chips × 16 devices × 6 GB (3.1 TB, about $153k). The best LPDDR5X design reaches 0.59–0.83× at
35 tok/s per user and 0.95–1.25× at 20; SOCAMM2 and DDR5 stay at or below 0.63×.

**Against the criteria: conditional.** V3.2 at 128k, 35 tok/s per user, GPU-equal: 1.30× with 0.47× throughput, below
the 1.5× / 0.5× support bar, and the winning memory is GDDR7, which fails the "capacity pays" condition. Not refuted
(1.10× in the reference setting). The shared-error reading (2.01×) would support it.

**What was learned.**
1. Long context helps the chassis, but not through cheap capacity. The ratio rises with context (0.94 → 1.08 → 1.30) because
   the B300 becomes capacity-bound and its compute idles, while the chassis buys capacity in the same GDDR7 parts (6 GB
   devices instead of 2–3 GB) that already give it bandwidth. The cost per GB of LPDDR5X does not beat that, because the
   index keys of every token are still read every step (about 1 GB per sequence per step at 128k), so bandwidth still
   matters.
2. **Sparse attention helps the GPU more than the chassis.** At 128k the model puts V3.2's B300 throughput at 6.4× R1's
   (24.8k vs 3.9k tok/s), so the dense R1 comparison (1.82×) is better for the chassis than V3.2's (1.30×). The prior that
   dense R1 would stay below parity was wrong: at 128k the B300's dense attention is the bottleneck, and the chassis is
   cheaper per unit of it.
3. **It all rests on attention efficiency (EXP07).** Post-hoc sensitivity (added after EXP07, not preregistered;
   results/EXP08/summary_eta.json), 128k, 35 tok/s per user, GPU-equal: with the chassis's attention efficiency at
   EXP07's launch-day values 0.078 / 0.162, V3.2 falls to 0.60× / 0.94× and R1 to 0.77× / 1.13×.

**Prior vs result.** Expected 1.3–2.5× at 128k with LPDDR5X or SOCAMM2: got 1.30× with GDDR7. Expected about parity at 32k:
0.94×. Expected R1 at 128k below parity: 1.82×.

**Deviations.** The `--eta` option of tools/run_exp08.py was added after the run, for the post-hoc sensitivity only.
