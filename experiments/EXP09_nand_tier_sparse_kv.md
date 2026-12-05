# EXP09: can a NAND tier hold DeepSeek-V3.2's sparsely read latent KV and make the chassis cheaper per token?

Preregistered 2026-12-05 03:00 PT (Claude Opus 5.5, session 7), before any case ran. Plan items 5.1 / 5.2 (memory media,
where NAND wins) and the search track's device level v2 (Decisions 2026-12-05: "a NAND tier is admitted only with a
placement whose per-step read share meets the lifetime rule").

## Why
EXP08 found the one shipping workload where resident bytes are not all read every step: DeepSeek-V3.2's sparse attention
(DSA) at long context. Per layer it reads every token's small index key (132 B) but only the top 2,048 tokens' latent KV
(576 B each). At 128k context a sequence keeps about 4.6 GB of latent KV of which about 1.6 % is read per step. EXP08's
winners still bought that capacity in GDDR7 (6 GB devices). The NAND lifetime rule (docs/nand_lifetime.md) allows SLC to
hold data of which a few per cent is read per step. So this is the first case where NAND could pay, and the search's
device level v2 should include a NAND tier only if it can.

A first estimate (made while writing this note, not a run) says the binding limit may be **writes, not reads**: each
request's latent KV is written once when the prefill hands it over, and at 1k output tokens it lives only about 29 s
(1,024 tokens at 35 tok/s per user). For 300 sequences that is about 48 GB/s of NAND writes; over 5 years with 10⁵ P/E
cycles the tier needs about 75 TB of SLC to survive, about 50× the data it holds. So the question has two parts: does it pay
at the standard 128k/1k request, and how many decode tokens per written KV byte (multi-turn reuse of a session's KV,
long outputs) does it take to pay?

## Question
For DeepSeek-V3.2 FP4 at 128k (and 64k) input context, 35 tok/s per user: does adding a NAND tier that holds the latent
KV (index keys, weights and everything else stay in DRAM) raise the best chassis's tokens/s per dollar of four-year cost
versus the best DRAM-only chassis, and versus HGX B300? As a function of D, the decode tokens generated per write of a
sequence's KV (D = 1,024 is one 128k/1k request with no reuse; 4k, 16k and 64k stand for multi-turn agent sessions whose
KV is reused across turns, or long outputs).

## Method (fixed now)
* **Tier model** (new, `model/nand_tier.py`, used by `model/gpu_step.py` only when a device has a `kv_tier`, so the GPU
  baseline is unchanged; tested). NAND types from data/tech_envelope.yaml and search/nand.py:
  - *low-latency SLC* (XL-FLASH class): 4 KB page, tR 3/4/5 µs, 16 planes, 128 Gb die, P/E 10⁵, read-disturb limit 10⁶;
  - *planar SLC*: 4 KB page, tR 12/25/25 µs, 2 planes, 32 Gb die, P/E 10⁵, read-disturb 10⁶;
  - *pSLC on 3D TLC*: 16 KB page, tR 15/20/30 µs, 6 planes, 1 Tb TLC die used as 341 Gb pSLC, P/E 3×10⁴/5×10⁴/10⁵,
    read-disturb 5.5×10⁴/10⁵/5.2×10⁵.
  Favourable / mid / unfavourable values are taken as listed (favourable first) where the envelope gives a range.
* **Reads:** one page sense per (token, layer) selected (top-2,048 tokens are assumed scattered: no two selected tokens
  share a page; a clustering factor is a sensitivity only). The plane is busy tR per sense, so a die gives planes ÷ tR
  senses/s. The channel transfers only the 576 needed bytes (random column read) at 0.75 × the channel rate (2.4/3.6/4.8
  GT/s, favourable = 4.8) plus 0.2 µs command overhead per sense [estimate]. Senses are run at ≤ 70 % of the die and
  channel limits (queueing headroom) [estimate]. The NAND time per step runs in parallel with DRAM reads; the exposed
  latency L × (tR + 2 µs LDPC decode [estimate]) is added to every step (the selection is known only after that layer's
  indexer runs), conservative because microbatch overlap could hide it.
* **Capacity:** the tier holds latent KV at ≤ 90 % fill; DRAM holds weights, index keys and the rest.
* **Lifetime (5 years, hard constraint):** P/E per block per second = host writes ÷ physical tier capacity
  (write amplification 1.0/1.2/2.0 [estimate]: KV is written sequentially and freed per request) + read-reclaim writes
  (search/nand.py rule, with read fraction = senses per step ÷ physical pages). Host writes = batch × latent KV per
  sequence ÷ (D ÷ u). The tier is made as large as the lifetime needs (in whole dies), and its cost and power count.
* **Cost and power:** NAND die $/GB: low-latency SLC 1.0/1.6/3.3 (Kioxia FL6 XL-FLASH retail $1.64–2.00/GB as the mid and
  an upper reference for raw dies [retail listing, assets/prices.csv]), planar SLC 0.67/0.89/3.3 (TLC raw $0.222–0.331/GB ×
  SLC premium 3/4/10 [envelope]), pSLC 0.45/0.67/1.0 (TLC raw × 3 bits per cell). Per channel on the chip: controller,
  LDPC and PHY 1.0/1.5/2.5 mm² and 0.5/0.8/1.2 mm of die edge [estimate; no public figure]; packaging $1/2/4 per NAND die;
  board 150/200/300 mm² per 4-die package [estimate]. Energy: array 20 pJ per sensed bit (envelope typical; 8–102) × the
  whole page per sense, IO 2.85 pJ/bit [envelope] on transferred bytes. The provisioning rule of evaluator v2 does not
  apply here (hand-design grid with mid inputs, as EXP08), so results compare with EXP08 directly.
* **Grid** (hand-design track, as EXP08; not a discovery search): EXP08's GDDR7 and LPDDR5X designs × NAND tier {none, each
  type} × NAND channels per chip {4, 8, 16, 32} × dies per channel {1, 2, 4, 8}. Best design per case by tokens/s per dollar.
* **Cases:** V3.2 FP4 × input context {131,072; 65,536} × D {1,024; 4,096; 16,384; 65,536} × settings {GPU-equal
  overheads, reference}, 35 tok/s per user. GPU side as EXP08 (model-only × DeepSeek-R1's 8k factor). The step model and
  the GPU side keep 1k output tokens per request; D changes only the tier's write rate. Ratios "as fitted" and "shared
  error", as every experiment since EXP06.

## What would support or refute
* **NAND pays (supports the capacity side of the hypothesis for this workload):** at 128k, reference setting, some D ≤
  16k gives a NAND-tier chassis ≥ 1.15× the tokens per dollar of the best DRAM-only chassis (EXP08: 1.10× vs B300 in the
  reference setting), within the 5-year lifetime. Then device level v2 gets a NAND latent-KV tier.
* **NAND does not pay:** < 1.05× the DRAM-only chassis for every D ≤ 16k at 128k. Then the search keeps NAND out of the
  design language for dense and sparse decode, and only parked-session capacity remains to test.
* Between: conditional; report the break-even D.
* Adversarial check, required before any "pays" claim enters the deck: the same trick is open to the GPU. An HGX B300 could
  keep latent KV in its hosts' DDR5 (or on SSDs) and fetch the selected tokens over PCIe/C2C. If NAND pays for the
  chassis, a follow-up must model the GPU with host-memory latent KV.

## Prior
At D = 1k the NAND tier does not pay (write endurance needs about 50× the data's capacity in SLC). Break-even near D ≈ 8–16k
with pSLC or low-latency SLC, and at most a 1.1–1.3× gain over DRAM-only at D = 64k, because the index keys (about 1 GB
per sequence per step at 128k) still need DRAM bandwidth.

## Budget
About 2 × 8 × 2 = 32 cases; grid × tier options ≈ 30× EXP08's per-case work, cut by restricting to GDDR7/LPDDR5X and the
designs within 2× of EXP08's best. About 2–3 CPU-hours on 2 niced Mac workers. No GPU.

## Results (2026-12-05, session 7) `[model]` tools/run_exp09.py → results/EXP09/cases/, tools/exp09_analyze.py → results/EXP09/analysis.json
16 cases, 5,772 designs each (156 GDDR7/LPDDR5X base designs × 37 tier options), about 10 minutes on 2 Mac cores.
Chassis ÷ HGX B300, tokens/s per dollar of **four-year cost** (the preregistered metric); in brackets, the gain over the best
DRAM-only chassis in the same case. The best tier is low-latency SLC (XL-FLASH class) in every case.

| DeepSeek-V3.2, 35 tok/s per user | DRAM-only | D = 1k | D = 4k | D = 16k | D = 64k |
|---|---|---|---|---|---|
| 128k, GPU-equal overheads | 1.030 | 0.436 (×0.42) | 0.607 (×0.59) | 0.639 (×0.62) | 0.639 (×0.62) |
| 128k, reference | 0.873 | 0.364 (×0.42) | 0.509 (×0.58) | 0.547 (×0.63) | 0.547 (×0.63) |
| 64k, GPU-equal overheads | 0.790 | 0.370 (×0.47) | 0.430 (×0.54) | 0.430 (×0.54) | 0.430 (×0.54) |
| 64k, reference | 0.656 | 0.292 (×0.45) | 0.356 (×0.54) | 0.356 (×0.54) | 0.356 (×0.54) |

Planar SLC reaches ×0.14–0.19 and pSLC ×0.17–0.25 of DRAM-only. The DRAM-only winner is EXP08's design in every case (32 chips
× 16 GDDR7 × 6 GB, 500 FLOP/B).

**Against the criteria: NAND does not pay.** At 128k in the reference setting the best gain for D ≤ 16k is ×0.42 / ×0.58 /
×0.63, all below the 1.05 "does not pay" line. The prior (does not pay at D = 1k; break-even near D ≈ 8–16k) was half
right: writes do kill it at D = 1k, but it never breaks even at any D.

**Mechanism.** Writes bind only at small D: from D ≈ 16k on, the result no longer changes. What binds then is the **random
read rate**. Each sequence needs about 125k scattered reads of 576 B per decode step (61 layers × 2,048 selected tokens),
about 2 million reads per second per sequence at 35 tok/s per user with speculative decoding. A NAND channel delivers about 2.4 million such reads per second (command
overhead dominates a 576-byte transfer), and a pSLC die only 0.3 million (6 planes per 20 µs). At D = 64k in the reference
setting the best SLC-tier design costs the same as the DRAM-only one ($154k vs $153k: 8 TB of NAND replaces 1.5 TB of GDDR7)
but delivers 0.58× its tokens, because NAND read time lengthens attention from 14 to 24 ms per step and the channels'
die edge displaces compute. pSLC must add so many dies for read rate that it carries 175 TB of unused capacity.
NAND sells capacity; this workload needs random reads per second, which GDDR7 provides almost for free alongside its
bandwidth.

**Post-hoc sensitivity (added after the preregistered cases; results/EXP09/sens/).** Every tier input at its favourable
envelope value (tR 3 µs, 4.8 GT/s channels, 0.1 µs command, cheapest NAND) and, separately, selected tokens clustered four
to a page: the best tier then reaches ×0.87–0.94 of DRAM-only at D = 4k and ×0.92–0.99 at D = 64k (128k, both settings;
low-latency SLC with clustering). It approaches but never reaches the DRAM-only chassis. The negative result is robust.

**What follows.**
1. The search's device level v2 gets **no NAND tier for decode reads**: dense workloads fail the lifetime rule and sparse ones
   fail on read rate and cost. The adversarial GPU check (host-memory latent KV for the B300) is not needed, since nothing
   pays for the chassis.
2. The one NAND role left to test is **capacity for parked agent sessions** (KV that is not read at all until a session
   resumes), Plan 2.6's remaining item, which needs a serving-level model of parking and resume (Phase 4).
3. Cheap capacity in general has now failed three ways (EXP02–EXP04 DDR5/LPDDR5X, EXP08 LPDDR5X/SOCAMM2, EXP09 NAND): for
   decode, capacity must come with bandwidth and random-access rate, which is what GDDR7 sells.

**Limitations.** NAND controller, LDPC and PHY area and shoreline per channel, the command overhead, 0.05 W idle per die and
packaging are [estimate] (no public figures). Per-layer selections are assumed independent; MTP verification reads one
top-k set per sequence, as the DRAM path does (both sides). The exposed latency (61 × (tR + 2 µs) ≈ 0.4 ms per step for
low-latency SLC) is small next to the read-rate limit. The step model and the GPU side keep 1k output tokens per request;
D changes only the write rate.

**Correction found while setting this up (EXP08).** EXP08's note and slide label its ratios "per dollar of four-year cost",
but tools/run_exp08.py (via run_exp03) ranks by purchase price, like EXP02–EXP07's headline "per $" column. Per dollar of
four-year cost the same EXP08 cases are lower: V3.2 at 128k 1.03× (GPU-equal) / 0.87× (reference) instead of 1.30× / 1.10×;
at 64k 0.79× / 0.66× instead of 1.00× / 0.83× (this table, DRAM-only column, which reproduces EXP08's winning design).
EXP08's note and slide are corrected.
