# EXP08: long-context decode with sparse attention (DeepSeek-V3.2), where capacity beyond bandwidth × time should pay

Preregistered 2026-12-05 01:35 PT (Claude Opus 5.5, session 6), before any case ran. Plan item 2.6 (sparse-read workloads).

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

## Results
(to be filled in after the run)
