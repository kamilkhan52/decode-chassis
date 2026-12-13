# Can a decode-only chassis beat the GPU server? Final report

Draft 3, 2026-12-13 00:15 PT (Claude Opus 5.5, research session; Plan Phase 8), after two review rounds (each two fresh reviewers
and a number verifier; `docs/final_report_review/LEDGER.md`).

Every number carries a provenance tag:
- `[vendor spec]`, `[paper]`;
- `[measured]`: public benchmark runs, or our own GPU runs;
- `[sim]`: NVIDIA AI Simulate driven by our timing tables;
- `[model]`: our analytical model;
- `[estimate]`: reasoning given in the text;
- `[model × sim]`: a model ratio multiplied by a replay adjustment.

Short codes such as [E42] name the experiment behind a number. Appendix B lists them in words, Appendix A defines the terms, and
Appendix C gives the files.

## Summary

**The question (Kamil, 2026-12-04).** Can a decode-only system built from contemporary parts match the decode performance of the
GPU server that occupies the same space, at lower cost? The idea was to spend a chassis on memory. Many inexpensive compute chips,
each with commodity memory (DDR5 RDIMMs, memory over CXL, LPDDR, GDDR7), would carry only the compute that decode needs. Slower
media such as SLC NAND would hold capacity. The GPU server is an HGX B300 (eight GPUs, 10U, 14 kW); a GB300 NVL72 rack is the
rack-level baseline.

**Same space.** No design matches the B300 in the same space. The best chassis designs deliver 0.3–0.7× the B300's decode tokens
per second in the same 10U and a similar power budget (12–14 kW). They cost 0.44–0.57× as much over four years
(Section 2.4). So the question becomes whether about two chassis (three or more on DeepSeek-R1), which also take two to three
times the space, cost less than one B300 for the same tokens. That is the per-dollar comparison below.

**Per dollar.** The measure is decode tokens per four-year dollar: purchase price plus four years of electricity and facility
cost at provisioned power. It is given as the chassis figure divided by the B300's, at 35 tokens/s per user. Both sides use
speculative decoding, and the chassis's chips and in-package memory are sold at a seller's margin of 0.5. The answer depends on
the model's attention design. It also depends on a property of the GPU we could not measure: how much faster its best software
runs than our model of it. The table shows two readings of that; a third, launch-day software, is given for DeepSeek-R1.

| Model served | Chassis software as modelled (central) | Chassis software matching the GPU's measured advantage (upper) | Verdict |
|---|---|---|---|
| DeepSeek-R1 (latent attention, mixture of experts) | HBM3E per chip 0.66, HBM4 per chip 0.59, GDDR7 behind chiplets 0.55, GDDR7 on the chip 0.47 | 1.02, 0.91, 0.85, 0.72 | **Loses** unless the chassis's attention software reaches the GPU's; then even at best. With launch-day kernels 0.21–0.42 |
| Qwen3-235B (grouped-query attention, mixture of experts) | HBM4 0.83–0.97 chat, 0.92–1.08 coding, 0.99–1.16 long conversation; HBM3E 0.77–0.89, 0.95–1.11, 0.94–1.10 | HBM4 1.28, 1.43, 1.53; HBM3E 1.18, 1.47, 1.45 | **Behind on chat, about even on coding and long conversation** as modelled; ahead by 1.2–1.5× with matching software |
| Llama-3.1-70B (dense) | HBM3E 1.65, HBM4 1.24 chat / 1.00 coding against a B300 calibrated on 132 public Llama runs (72 on TensorRT-LLM), which show no GPU advantage | same | **Open**: 0.60–1.65; the calibrated reference (1.0–1.65) is favoured by the public runs, 0.60–1.01 if the B300 had DeepSeek-R1's advantage |

Sources: R1 [sim, E44 replay; ×1.546 in the upper column, model]; Qwen3 [model × sim; E53, E57, E66]; Llama [model × sim; E52,
E63]. The Qwen3 ranges in the central column span the GPU advantage itself, which is borrowed from either DeepSeek-R1 (×1.546)
or the Qwen family (×1.33). Neither is preferred (Section 4.1). In the upper column the borrowed factor cancels, because both
sides get it.

**What this means.**
1. **The original idea does not work.** Many small chips on commodity memory reach at most about half of the B300 per four-year
   dollar on real DeepSeek-R1 traffic (GDDR7 on the chip, 0.47) and 0.15–0.72 in the steady model on the six other models scored.
   A chassis can match the B300's memory bandwidth but turns it into far fewer tokens. A NAND tier for the KV cache, memory over
   CXL as the primary memory, and custom DRAM dies each made the design worse (Section 6). CXL as a separate KV-capacity tier was
   not tested.
2. **What comes closest is a GPU-like shape.** It uses about nine large compute chips, each with 7–8 HBM stacks on an interposer,
   joined by a 2-D torus of direct links. Hyperscaler accelerators already ship this pattern of few large HBM chips on direct-link
   tori (Section 7). HBM per chip entered the design space by hand, after an analysis of why small chips lose; the searches then
   confirmed it as the best shape found. They did not find a new kind of memory or system.
3. **That shape's case is a pricing case, not an architectural one.** It is two half-size boxes sold at a merchant margin
   against one B300 carrying NVIDIA's. On grouped-query models it is behind to about even per dollar as modelled. It wins clearly
   only if its software matches the B300's best, or its memory is priced lower than assumed (HBM4 at its 2H26 contract price), or
   the HBM4 design's seller's margin is 0.27–0.42 or below at the GPU-favourable end (Section 8). Four things not in these numbers
   all weigh against the chassis: design cost (a $300M design over 5,000 chassis lowers every ratio by about 17–21 %, Section 9);
   the next GPU (an HBM4 chassis would ship against Rubin, where it scored 0.97 on Qwen3 coding, 0.69 on chat and 0.36 on R1
   before drafts, Section 8); GPU software from January 2026; and FP4, which was not compared.
4. **Rack level** (GB300 NVL72): the same in kind per dollar. At the mid rack price DeepSeek-R1 reaches 0.66 and Qwen3 HBM4
   0.86–1.12 as modelled. Per rack of floor space, four chassis deliver about 0.21–0.27× the rack's Qwen3 tokens (Section 5.4).
5. **For a buyer of whole serving systems the stakes are smaller.** Counting the prefill GPUs both sides need moves every ratio
   toward 1.0 (DeepSeek-R1 0.92–0.97 without the software credit; Section 8), because decode is only part of the bill.

**How far to trust this.** Every chassis number comes from our analytical model, which reproduces measured GPU runs within 7–18 %
(held out) but predicted steps 46–55 % faster than we measured on our own H100 runs with vLLM, and assumes the chassis pays the
same fixed per-layer time as a GPU (Section 3). The traffic adjustments were measured without speculative decoding. The Qwen3 range
and the Llama reference were set by experiments with exploratory readings (Section 3.4). The reviews were by agents of the same
model family as the author.

## 1. What was asked and how it is measured

The question has two parts: performance in the same space, and cost. Performance in the same space is reported as decode
tokens per second per box at a fixed speed per user, against the B300 in the same 10U, and as tokens per kW of provisioned
power. Cost is folded into tokens per four-year dollar.

Throughput is always measured at a fixed speed per user. 35 tokens/s per user is an interactive chat speed: one token about
every 29 ms. It is the speed at which the public B300 frontier is densest. 20, 50 and 75 tokens/s were checked as
sensitivities. Ratios are chassis ÷ B300 throughout; above 1.0 favours the chassis.

Decode only: both sides are decode machines whose prompts are processed (prefilled) on other GPUs. The B300's measured runs are
disaggregated runs of this kind [measured, InferenceX]. Counting the prefill GPUs into both bills moves every ratio toward 1.0
(Section 8).

## 2. What was compared

### 2.1 The GPU baselines

**HGX B300**:
- 8 × B300, 2.1–2.3 TB HBM3E, 64 TB/s, 36 PFLOP/s dense FP8 (about 560 FLOP per byte of memory bandwidth), 10U [vendor spec,
  `data/specs.yaml`].
- Price $425k (low $400k, high $500k) [estimate, public quotes, `assets/prices.csv`].
- Energy and facility at 14 kW: $6,297 per kW over four years, made up of electricity $3,364 and facility $2,933 [estimate].
- Four-year cost $513k at mid inputs. At the low and high B300 price every ratio in this report moves by ×0.95 and ×1.15.

Its decode throughput is the better of its measured frontier and our model:
- **DeepSeek-R1** (FP4, 8k tokens in / 1k out, 35 tokens/s per user, multi-token prediction): 45,281 tokens/s per server, from
  public InferenceX disaggregated runs with January 2026 TensorRT-LLM builds [measured; E06 corrected the length basis].
- **Qwen3-235B and Llama-3.1-70B**: no B300 run exists. The baseline is our step model with a measured advantage factor borrowed
  from the nearest model that has runs (Section 4.1).
- **Precision:** both sides run the same precision per model. FP4 for DeepSeek-R1. FP8 for Qwen3 and Llama, because the public
  runs that calibrate those models are FP8. The chassis's compute per byte is counted at FP8. FP4 on both sides was not run; it
  would likely favour the GPU, which has about 1,690 FP4 FLOP per byte against the chassis's 150–300 at FP8.
- **Software age:** newer software would raise the B300; that was not tested. Both omissions lean toward the chassis.

**GB300 NVL72** rack:
- 5,932 tokens/s per decode GPU at 35 tokens/s per user on DeepSeek-R1 [measured, InferenceX], against the B300's 5,660.
- Price $3.70M / $4.00M / $4.97M, 135 kW [estimate] [E41].
- Per four-year dollar, B300 ÷ NVL72 is 0.94 / 1.00 / 1.20 over the rack's price range (B300 at its mid price). Server-level
  ratios therefore carry to rack level within that band.

**HGX H200**: used only as calibration data [E01, E52]. No ratio against it was carried, because the B300 is the stronger baseline
per token and a ratio against the H200 could only flatter the chassis.

**HGX Rubin NVL8**: modelled from public specifications, with an analyst-based price of $584k–969k, as a sensitivity [E48].

### 2.2 The chassis

A chassis is one 10U enclosure. It must stay under 14 kW with every energy input at its unfavourable value.

The design space (`search/evaluator.py`) covers:
- the number and size of compute chips, and compute per byte;
- memory type and attach: DDR5 RDIMM, MRDIMM, LPDDR5X, GDDR7 on the chip or behind memory-interface chiplets, custom DRAM dies on
  an organic package, HBM3E and HBM4 on an interposer, memory over CXL, a NAND tier;
- split logic dies, the fabric (switched, torus, mesh, full mesh) and link rates.

Every device parameter sits inside a technology envelope with sourced low, mid and high bounds (`data/tech_envelope.yaml`).
Hard rules cover:
- die size and reticle;
- package reach and perimeter (HBM stacks and SerDes lanes share the logic die's edge);
- interposer and substrate area, board slots;
- power per device and per chassis.

The three final designs, at mid inputs [model, evaluator v5.7]:

| Design | Chips × memory per chip | Capacity | Bandwidth | FLOP per byte | Purchase price | Provisioned power | Four-year cost |
|---|---|---|---|---|---|---|---|
| HBM3E per chip | 9 × 8 stacks × 24 GB, two logic dies, 64-lane 2-D torus | 1.73 TB | 74 TB/s | 300 | $148k | 12.2 kW | $225k |
| HBM4 per chip | 9 × 7 stacks × 24 GB, two logic dies, 64-lane torus | 1.51 TB | 129 TB/s | 150 | $205k | 13.6 kW | $291k |
| GDDR7 behind memory-interface chiplets | 9 × 64 devices × 3 GB, two logic dies, torus | 1.73 TB | 65 TB/s | 280 | $157k | 13.1 kW | $239k |

The final designs hold less memory than the B300 (1.5–1.7 TB against 2.1–2.3 TB). Memory capacity per box was not what decided
the comparison; memory bandwidth per compute chip was (Section 7). "GDDR7 on the chip" below is the commodity search leader,
32 chips × 16 GDDR7 devices; the earlier hand design had 24 chips × 16 devices.

### 2.3 What the prices contain

**Seller's margin** m is (price − cost) ÷ price, applied to the compute chips and to the memory in their package. At m = 0.5
the buyer pays twice build cost, and that includes doubling the memory's contract price, as a GPU vendor does when it sells HBM
inside its module. Board-mounted memory (GDDR7) is charged at its contract price without margin. A system integrator's markup of 13 % then applies
to the whole bill [estimate from public integrator and ODM gross margins].

The purchase price breaks down as follows [model, `search/evaluator.py` `build_design`, mid inputs]:

| Part | HBM3E design | HBM4 design | GDDR7 chiplet design |
|---|---|---|---|
| Compute chips: two logic dies each (about 370–400 mm² apiece in the HBM designs, N4/N5 wafer at $18.5k) on an interposer (about $0.36 per mm², about 2,200 mm²), margin included | $29k | $27k | $72k (incl. the memory-interface chiplets) |
| Memory: HBM at price × 2 (margin) ÷ package assembly yield (0.83 / 0.85); GDDR7 at price | $62k ($15/GB HBM3E) | $114k ($32/GB HBM4) | $26k ($15/GB GDDR7) |
| Fabric (SerDes cables and connectors) | $9k | $9k | $9k |
| Host CPU, NICs | $20k | $20k | $20k |
| Boards, power and cooling, mechanical | $10k | $10k | $12k |
| Bill of materials | $131k | $181k | $139k |
| Price (× 1.13 integrator markup) | $148k | $205k | $157k |

Each compute package costs about $1.6k to build. Doubling that would add about 15 % to the HBM3E design's four-year cost
[model, arithmetic].

Memory prices are dated in `assets/prices.csv`. HBM3E $15/GB is the model's mid estimate from several 2026 reports (the press
contract figure is $12.4/GB). HBM4 $32/GB is the press-reported 2027
level (4 USD/Gb). Its 2H26 level is $16/GB (2 USD/Gb, DigiTimes via Seoul Economic Daily, July 2026) [estimate, press report].

The B300's $425k is a server price with the same scope (GPUs, HBM, NVLink, host, chassis). NVIDIA's margin is inside it; the
evaluator does not separate it.

**Not included:**
- design and engineering cost for a new chip and its software (Section 9);
- the volume needed to buy HBM and interposer packaging at contract prices;
- a separate charge for the network that moves each request's KV cache from the prefill GPUs. Both sides carry their own NICs,
  and the transfer is timed in the replays.

### 2.4 Throughput in the same space

Tokens per box = per-dollar ratio × (chassis four-year cost ÷ B300 four-year cost). Per kW, the result is then divided by the
power ratio. [model, arithmetic on the table above]

| Case (central reading) | Per four-year $ | Tokens per box ÷ B300 | Tokens per provisioned kW ÷ B300 |
|---|---|---|---|
| DeepSeek-R1, HBM3E per chip | 0.66 | 0.29 | 0.33 |
| Qwen3 chat, HBM4 per chip | 0.83–0.97 | 0.47–0.55 | 0.48–0.56 |
| Qwen3 coding, HBM4 per chip | 0.92–1.08 | 0.52–0.61 | 0.53–0.63 |
| Qwen3 coding, HBM3E per chip | 0.95–1.11 | 0.42–0.49 | 0.48–0.56 |
| Qwen3 long conversation, HBM4 | 0.99–1.16 | 0.56–0.66 | 0.58–0.67 |
| Llama-70B chat, HBM3E per chip (calibrated B300) | 1.65 | 0.72 | 0.83 |

In a site limited by power or floor space rather than capital, the B300 is the better machine for every model tested.

## 3. How the numbers were produced

### 3.1 Three layers

1. **A step-time model.** It predicts the time of one decode step on any machine (`model/decode_step.py`, `model/gpu_step.py`).
   The step covers:
   - bytes read (active weights and the KV cache);
   - FLOPs, and the experts touched at batch B;
   - the parallel layout;
   - collectives (cross-chip exchanges);
   - a fixed time per layer.

   Calibration used 861 of 1,220 public InferenceX GPU runs. Held-out median error was 7 % on GB300 and 18 % on gpt-oss [model
   against measured, E01].

   Fixed per-layer and collective time is a large share of a step: about 9 ms of a 20 ms DeepSeek step at 50 tokens/s per user.
   It is fitted to measured GPUs and charged equally to the chassis ("GPU-equal overheads").
2. **An evaluator.** It builds a chassis from the design space and checks the hard rules. It then times every workload with the
   step model and scores tokens per four-year dollar against the B300 (`search/evaluator.py`, versions v1 to v5.7). Each version
   adds a tested rule and passes a regression check. Held-out scoring re-runs a design on models, speeds and prices the search
   never saw.
3. **Serving replays.** NVIDIA AI Simulate replays public request traces, with the chassis supplied as a timing table (within
   0.5 % of the step model) [E13]. Each replay finds the highest request rate at which the machine still meets:
   - the speed per user, at the 90th percentile of time per output token;
   - a limit on time to first token (TTFT, which includes the queue wait and the prefill on the GPUs), 99th percentile ≤ 2 s in
     the steady part of the run [E49, E51].

   The long-conversation trace used the 90th percentile instead. On that trace the B300's own 99th percentile is a 2.1–2.5 s
   prefill floor for 100k-token prompts, so the 99th-percentile rule would reject every machine. The 90th-percentile rule never
   binds there and gives the same result as no TTFT limit, for both machines [E66, amendment before any chassis run].

   Throughput on traffic ÷ throughput in the steady model is each machine's traffic factor. A published ratio is the steady ratio
   at the trace's own lengths × (chassis factor ÷ B300 factor).

   The B300 is also timed by our own table, like the chassis, and the better of the two B300 factors is kept [E47]. On coding
   traffic the table B300 loses less than AI Simulate's (0.846 against 0.794), so its factor was used, which cut HBM4 from 1.62 to
   1.52 before drafts. On chat the table B300 loses more (0.788 against 0.836), so AI Simulate's factor was kept. On the
   conversation trace the table factor (0.800 against 0.757) cut the chassis by 5 %. The rule always favours the GPU.

   The traffic factors were measured without speculative decoding, on layouts chosen at 8k tokens in, and are multiplied onto
   ratios computed with it. Speculation changes the batch and the step time on both machines, so its effect on the traffic
   adjustment could differ between them. This was not measured.

### 3.2 Checks against measurements and other tools

- **AI Simulate against measured B300 runs:** 13 runs with SGLang, median error 5.6 % (ours 12 %). Against TensorRT-LLM at large
  batch, AI Simulate's step times are 27–30 % longer than measured and our model's about 40 % longer, on three points at
  batch 247–1,809 [sim, measured; E12]. At the operating point the measured frontier is 1.546× our model's throughput (Section 4.1).
- **Our frozen model on one H100 NVL with vLLM:** it failed a whole-model check, with 53 % and 46 % median error on two small Qwen3
  models against a 15 % limit [measured, E16]. Every prediction was faster than measured, by 46–55 %: the effective bandwidth
  reached was 23–32 % of specification at batch 1–16. The model assumes software at least as efficient as the GPU frameworks it
  was fitted to. A chassis with a less mature stack would sit below the central reading, toward the launch-day one. This is one
  reason the B300 side uses measured frontiers.
- **MLA attention kernels:** a plain Triton kernel reached 0.25× the best public kernel on H100 and 0.51× on L40S [measured, E07].
- **Sub-models checked against public tools:**
  - CACTI 7 die area: 46–64 % high, not admitted [E25].
  - LLMCompass die area: B300 −33 %, not admitted [E26].
  - Ramulator DDR5 bandwidth: within 1.6 % read-only [E24].
  - Chiplet Actuary: within 8 % of AMD's EPYC cost ratio, admitted for relative cost [E27].
  - Open-source channel analysis: corrected to within 0.32 dB of published 802.3ck results before the fabric routes were checked
    [E40].

### 3.3 Searches

Every design-space search used OpenEvolve, an open-source evolutionary search guided by a language model, pinned and unedited.
Proposals came from Claude Opus 5.5. Islands were seeded from different known designs, and the archive kept one design per niche.
Each run had a preregistered budget (six runs, E05 to E44). Grids complemented them: 54,336 designs in E43, and 32,585 feasible
designs re-scored on evaluator v5.7 for the Pareto front.

Three times the leading design exploited a physical limit the evaluator lacked:
- per-die column bandwidth [E10];
- package reach and die size [E29];
- the shared HBM and SerDes perimeter [E43 review].

Each became a rule, and the leaders it admitted were withdrawn.

### 3.4 Review record

Each headline result was reviewed by a fresh agent working from code and results only, before it reached the deck. The
reviewers were Claude Opus 5.5 or Fable 5.2; 21 review files are under `results/`. Reviews changed the answer several times:
- E03's review found the shared model about 1.6× pessimistic on the B300 at the headline (1.65× before E06 corrected the measured
  frontier's length basis; 1.55× after).
- E43's review charged energy at provisioned power and replaced a four-model traffic blend with DeepSeek-R1-only values.
- E45's review length-matched the Qwen3 ratios.
- E50's review withdrew a speed result built on a weaker-than-available B300.
- E52's review changed the Llama reference.
- E66's review narrowed the long-context claim.

The reviewers share the author's model family, so this is not an independent human review.

Experiments were preregistered before running, with these exceptions:
- E59, E64 and E65 are exploratory and were not preregistered.
- E57 and E61–E63 were preregistered, with readings later labelled exploratory.
- The Section 8 sensitivity grids are exploratory.
- Two post-hoc parts are labelled in their notes (E12 part C, an E40 gate).

E57 and E59–E65 set the Qwen3 range, and the Llama reference changed after a review (E52: from 0.88–1.08 with R1's factor to
1.0–1.65 with the calibrated model, in the chassis's favour).

## 4. The two GPU properties we could not measure

### 4.1 The GPU's measured advantage over our model

On DeepSeek-R1 the measured B300 is 1.546× faster than our model of it at the operating point [measured against model, E06,
E55].

Where the gap comes from:
- It sits in TensorRT-LLM at large batch and long context on every Blackwell GPU. SGLang runs fit the model [E06, E12].
- Three hardware explanations were tested and rejected [E06]: the B300's faster softmax units (+20 % at most), overlap of
  collectives with compute (fits to zero), and the attention FLOP count (correct).
- What remains is a software effect, a kernel or a scheduling effect, or the batch estimate for those runs. It is not shown to
  depend on Blackwell hardware.

How the chassis is treated:
- **Central reading:** the chassis's software is the step model at GPU-equal overheads. That is SGLang-class software, neither
  launch-day nor TensorRT-LLM-class.
- **Upper reading:** the chassis gets the same 1.546× (a ruling of 2026-12-05 requires both readings to be shown). On
  DeepSeek-R1 this lifts the HBM3E design from 0.66 to 1.02.
- **Lower reading:** a new chip at launch, with portable attention kernels at E07's measured 0.25–0.51× of the best. On
  DeepSeek-R1 the HBM3E design falls to 0.25–0.42, and HBM4 to 0.21–0.36 [model, held-out launch-day case of the evaluator,
  scaled to the replayed value].

E07 measured only latent-attention kernels; mature portable kernels exist for grouped-query attention.

Qwen3-235B and Llama-70B have no B300 runs, so the B300 reference borrows a factor:
- **Qwen3:** the factor is either DeepSeek-R1's 1.546 or the Qwen family's own 1.33. The Qwen factor comes from one speculative
  Qwen3.5 run on GB300 in its measured layout [E57]. A later check found that Qwen3.5's recurrent layers, which Qwen3 lacks,
  depress that run's speculation gain [E59]. Meanwhile R1's factor over-credits Llama by 1.35–1.49× [E52].
  - A fresh reviewer ruled that neither is preferred [E60]. The central Qwen3 numbers are therefore ranges: the low end with
    R1's factor, the high end ×1.166 (1.546 ÷ 1.326).
  - E59 says the Qwen family's 1.33 is depressed by Qwen3.5's recurrent layers, so Qwen3's own factor is likely higher than
    1.33, toward R1's: it favours the low end.
  - The truth may lie outside the range. A Qwen3 factor above 1.546 would lower the low end, and a factor near 1.0, as on Llama,
    would raise every Qwen3 number by about 1.3–1.5×.
- **Llama-70B:** the step model was refitted on 132 public B200 Llama-70B FP8 runs, 72 of them with TensorRT-LLM, and the refit
  on the TensorRT-LLM runs alone is used [E52]. It shows no DeepSeek-like advantage:
  - at 35–50 tokens/s per user, model step time ÷ measured is 0.935 (median), so the model is slightly faster than measured
    [E65];
  - one measured pair at batch 16 agrees [E64].

  With R1's factor, the B300 would run 13–38 % faster than the Llama model's own zero-overhead ceiling, which no public run
  supports. The calibrated model alone is therefore the central Llama reference. The R1 factor is shown only as a bound, which
  public data argue against.

### 4.2 Draft acceptance

Speculative decoding has a small draft head propose 1–3 tokens, which the full model checks in one pass (DeepSeek's built-in
version is called multi-token prediction). The acceptance α is the probability that each successive draft token is kept, given
that the earlier ones were. With high α, one pass over the weights yields two or more tokens, and the batch that fits a
fixed per-user speed grows. The B300 has the compute and memory capacity to exploit that; the HBM4 design, at 150 FLOP per byte,
has less of both.

On Qwen3 the B300 gains 1.9–2.8× from drafts (by context), and HBM4 0.56–0.74× of that [model, `results/PHASE7/spec_context.json`].
This is why speculation on both sides moved Qwen3 HBM4 on coding traffic from 1.52 (no drafts, R1 factor) to 0.92–1.08.

The values of α:
- DeepSeek-R1 uses α 0.71, fitted to measured B300 multi-token-prediction runs [E03].
- Qwen3 uses α 0.6, from a run-by-run check against public Qwen3.5 runs (0.52–0.63) [E53].
- Llama uses α 0.708, DeepSeek-R1's measured value reused [estimate].
- Public draft heads for Qwen3-235B report 0.62–0.72 on chat-like benchmarks and 0.74–0.84 on code [paper, model cards; E57];
  their definitions may differ from ours. The Qwen3.5 runs behind 0.6 have depressed speculation gain (E59), so 0.6 is likely low
  for Qwen3.

Benchmarks are not the replayed traces, so 0.6 stayed the default. The table gives HBM4 and HBM3E per chip at three
acceptances, low end – high end [model × sim; E53, E57, E66]. On the Bailian traces the Qwen-end factor is refitted at each α
from the same measured run, so factor and acceptance are not independent; at α 0.5 the refitted factor equals R1's and the range
closes. On the conversation trace the Qwen end is held at ×1.166.

| Trace | Design | α 0.5 | α 0.6 (default) | α 0.7 |
|---|---|---|---|---|
| Chat (2.2k in) | HBM4 | 1.00–1.00 | 0.83–0.97 | 0.74–1.00 |
| | HBM3E | 0.81–0.81 | 0.77–0.89 | 0.77–1.04 |
| Coding (5.8k in) | HBM4 | 1.03–1.03 | 0.92–1.08 | 0.88–1.19 |
| | HBM3E | 0.98–0.98 | 0.95–1.11 | 1.02–1.38 |
| Long conversation (12.4k in) | HBM4 | 1.15–1.34 | 0.99–1.16 | 0.88–1.02 |
| | HBM3E | 1.02–1.19 | 0.94–1.10 | 0.90–1.05 |

At the R1 end, higher acceptance lowers HBM4 (chat 1.00 → 0.83 → 0.74; at α 0.8, 0.66 chat and 0.82 coding) and barely moves
HBM3E (0.73 chat, 0.99 coding at α 0.8). At the Qwen end it holds or raises both. So at the public levels the ranges widen rather
than move one way. Acceptance also decides which HBM design leads.

Our draft path, used for both sides, over-credits a public EAGLE-3 measurement by 1.17–1.26× on one Llama pair [E64]. No
correction was applied (Decisions, 2026-12-12 04:40), because it is not known whether the error is shared.

## 5. Evidence by model

### 5.1 DeepSeek-R1 (latent attention): loses as modelled

| Design | Real traffic | Trace lengths matched | Steady at 128k | Software matching (×1.546) | Launch-day kernels |
|---|---|---|---|---|---|
| HBM3E per chip | 0.661 | 0.65 | 0.86 | 1.02 | 0.25–0.42 |
| HBM4 per chip | 0.586 | 0.59 | 0.70 | 0.91 | 0.21–0.36 |
| GDDR7 behind chiplets | 0.550 | 0.54 | 0.67 | 0.85 | n/a |
| GDDR7 on the chip | 0.469 | n/a | n/a | 0.72 | n/a |

All per four-year dollar, margin 0.5. Real traffic is from replays of the final designs on public Mooncake windows (9–14k tokens
in) [sim, E44]. Three digits are kept here only to match the source files; the model's own error is 7–18 %.

Memory price and margin:
- Cheaper memory does not rescue R1. HBM4 would need memory at 7 % of its evaluator price; the other designs do not reach 1.0 at
  any memory price tested (2–400 % of the evaluator's).
- No seller's margin at or above zero reaches 1.0 for any design [model, `results/PHASE7/spec_price.json`].
- So on DeepSeek-R1 the chassis loses unless its attention software matches TensorRT-LLM's best on Blackwell. Even then it is at
  best even (1.02).

The original hand design [E06, E36]: 24 chips × 16 GDDR7.
- 1.01× per purchase dollar in the steady model, but 0.88× with the switch tray it needs and 0.71× per four-year dollar.
- It draws 17.1 kW at unfavourable inputs, against the 14 kW limit.
- On traffic, 0.86–1.1× per purchase dollar, not settled.

**Why it loses.** E42 split the gap in tokens per TB/s of memory bandwidth between the 32-chip commodity chassis and the B300
(5.30×, closed within 2.4 %) into terms with a Shapley decomposition [model]. The terms, as multiplicative factors:

| Term | Factor | Reason |
|---|---|---|
| The B300's measured advantage over our model (software) | 1.55× | Section 4.1 |
| 32 small chips instead of 8 large | 1.53× | The largest hardware term on every workload (1.53–1.83×): a model too big for one small chip spreads each attention group and each expert exchange over chips |
| Compute per byte | 1.50× | Latent attention needs more FLOPs per byte than a chip sized to the roofline knee has |
| The busiest attention group on real traffic | 1.22× | |
| Fabric | 1.12× | |
| Memory efficiency | 1.09× | |

Without the software term the hardware gap is about 3.4×. The HBM designs remove most of the small-chip term but not the
compute-per-byte term. On the Pareto front of 32,585 designs, no design reaches both 0.75 on R1 and 1.0 on Qwen3 (steady, before
speculation).

### 5.2 Qwen3-235B (grouped-query mixture of experts): about even as modelled

Chassis ÷ B300 per four-year dollar, speculation on both sides, α 0.6. Ranges run over the borrowed GPU factor [model × sim]:

| Trace | HBM4 per chip | HBM3E per chip | GDDR7 behind chiplets | With matching software (HBM4 / HBM3E) |
|---|---|---|---|---|
| Alibaba Bailian chat (2.2k in) | 0.83–0.97 | 0.77–0.89 | 0.60–0.70 | 1.28 / 1.18 |
| Alibaba Bailian coding (5.8k in) | 0.92–1.08 | 0.95–1.11 | 0.74–0.86 | 1.43 / 1.47 |
| Mooncake conversation, full trace (12.4k in, 12,020 requests) | 0.99–1.16 | 0.94–1.10 | 0.78–0.90 | 1.53 / 1.45 |

Sources: E53 × E57; conversation E66.

Reading the table:
- On chat the chassis is behind at both ends of the range. On coding and long conversation the range straddles 1.0.
- At α 0.6 the two HBM designs are within 3–8 % of each other. They change order with the trace and with acceptance (near α 0.67
  on the conversation trace), and at other acceptances they differ by up to 20 %. Neither is preferred.
- GDDR7 behind chiplets loses on every trace.

Re-optimising for speculation did not help:
- None of 10,516 known designs reaches 1.0 on both Bailian traces at the R1 end (best 0.91 / 0.94) [E54 A].
- A re-sized HBM4 design with 9 chips × 6 stacks reaches 1.02–1.07 at the Qwen end only [E54 B].

**Combined uncertainty.** The central range carries only the borrowed factor. Other spans add to it:
- acceptance (Section 4.2): 0.74–1.38 at α 0.5–0.7;
- the B300 price: ×0.95–1.15;
- replay rules: 5–10 % on past changes;
- the shared fixed time per layer: ±20 % gives a coding span of 1.00–1.49 at 50 tokens/s without drafts.

Acceptance alone spans 0.74–1.38. With the B300 price, roughly 0.7–1.6, and wider again with the replay terms (the spans are
multiplied at their extremes, which overstates a combined band). "About even" means that this evidence does not separate the
chassis from the B300 on Qwen3 coding and long conversation; it does not mean a measured tie. On chat the chassis is behind.

**Where the bandwidth goes.** The HBM designs have more memory bandwidth than the B300 (74–129 against 64 TB/s) but deliver
0.42–0.61× its Qwen3 coding tokens, so about 0.26–0.42× its tokens per TB/s. No term-by-term split like E42's was run for them.
The evident causes [estimate]:
- less compute per byte (150–300 against about 560 FLOP per byte at FP8), which matters once drafts add verification work;
- less KV capacity per TB/s (1.5–1.7 TB against 2.1–2.3 TB), which limits the batch;
- the shared fixed per-layer time;
- an expert exchange over the torus in every step.

Expert load imbalance is modelled only through the expected number of distinct experts touched; hot-expert skew on real traffic
is not.

### 5.3 Llama-3.1-70B (dense): open

At 35 tokens/s per user, drafts on both sides, against the Llama-calibrated B300 [model × sim; E52, E53]:

| Design | Chat | Coding | If the B300 had R1's advantage (chat / coding) |
|---|---|---|---|
| HBM3E per chip | 1.65 | 1.65 | 1.01 / 0.93 |
| HBM4 per chip | 1.24 | 1.00 | 0.75 / 0.60 |
| GDDR7 behind chiplets | 1.28 | 1.31 | 0.73 / 0.75 |

The two readings differ by more than the factor 1.546, because they also differ on the chassis side. The central reading puts
both machines at the Llama-refitted overheads (35.6 µs per layer). The bound uses the TensorRT-LLM refit × 1.546 for the B300 and
keeps the chassis at the older 53 µs per layer [E52, E63]. At 50 tokens/s per user: HBM3E 1.64 / 1.63 against
0.81 / 0.75, HBM4 1.27 / 1.09 against 0.72 / 0.62 [E63]. The HBM3E design is the strongest chassis result in the project.

It stays "open" rather than "won" for three reasons:
- The public Llama data are B200 and from aggregated serving, not a B300 at the operating point.
- Llama's acceptance (0.708) is an estimate, and our draft path over-credits one measured Llama pair by 1.17–1.26× (Section 4.2).
- The B300 reference has no measured Llama run.
- The tokens per box are still 0.72× the B300's.

### 5.4 Rack level (GB300 NVL72)

DeepSeek-R1 (central): 0.62–0.79 (HBM3E), 0.55–0.70, 0.52–0.66 and 0.44–0.56 of an NVL72 rack per four-year dollar, over the
rack's price range [model, measured; `results/PHASE7/rack_carryover.json`].

Qwen3 with speculation, carried over through the B300 ÷ GB300 ratio on Qwen3 in NVIDIA's TensorRT-LLM 1.2.1 performance tables:
HBM4 per chip 0.86–1.00 on chat and 0.96–1.12 on coding at the mid rack price (0.81–1.34 over the rack's price range) [model × sim, `results/PHASE7/rack_qwen3_spec.json`]. This assumes the NVL72 gains from
drafts as the B300 does.

Floor space: four 10U chassis fit a 48U rack. They cost 0.24× an NVL72 rack over four years ($1.16M against $4.85M for HBM4).
At 0.86–1.12 per dollar they deliver about 0.21–0.27× the rack's Qwen3 tokens [model, arithmetic]. An earlier figure of 0.35×
was on the basis without drafts.

### 5.5 Other workloads (steady model only, no replays)

| Workload | HBM3E | HBM4 | GDDR7 behind chiplets | GDDR7 on the chip | Notes |
|---|---|---|---|---|---|
| DeepSeek-V3.2 at 128k (sparse attention; in the search set) | 0.96 | 0.73 | 0.80 | 0.52 | |
| Kimi K2 (latent attention; held out) | 0.54 | 1.04 | 0.29 | 0.15 | Fewer attention heads than DeepSeek, so less attention compute per byte, which may explain why HBM4 does better here [estimate] |
| gpt-oss-120b (held out) | 1.19 | 1.35 | 0.98 | 0.72 | |
| Qwen3.5-397B (held out) | 0.90 | 1.19 | 0.71 | 0.37 | Its B300 reference later fell 6.7 %, which would raise these by about 7 % [E56] |
| Qwen3-235B, Llama-70B, steady | 0.93, 1.07 | 1.41, 1.58 | 0.70, 0.89 | 0.36, 0.47 | Before drafts; replayed values with drafts are in Sections 5.2–5.3 |

All four are on the basis without drafts [model, `results/PHASE7/sensitivity.json`]. They carry the same borrowed-factor question
as Qwen3 [E61] and were never replayed.

The early GDDR7 hand design reached 1.03 per four-year dollar on DeepSeek-V3.2 at 128k [E08]. That was on an early evaluator,
before the switch-tray and power rules it fails.

## 6. What happened to the original hypothesis

The hypothesis had four parts. Each was tested.

1. **Aggregate commodity memory bandwidth over many inexpensive chips.** Bandwidth was never the binding problem. A 32-chip
   GDDR7 chassis had 61 TB/s against the B300's 64 [E41]. Converting bandwidth into tokens was the problem:
   - small chips split every attention group and expert exchange (1.53–1.83×);
   - 32 chips need a switched fabric whose parts cost $53k, while a cheap torus loses 0.58 → 0.45 with that many chips [E37];
   - compute sized to the roofline knee is too little for latent attention and for drafts.

   Among commodity memories GDDR7 always won. Its cost per GB/s at chip level is $0.61–1.11, against $3.8–13 for LPDDR5X and
   $16 for DDR5 RDIMMs (PHY, die edge, package and board included) [model, `tools/cost_per_bw_chip_level.py`]. At build cost,
   HBM3E and GDDR7 cost about the same per TB/s ($352 against $375) [model, E43]. HBM's advantage is that one compute chip can
   hold 7–8 stacks, several times GDDR7's bandwidth per chip. When HBM was added to the design space in E43, the scores rose.
2. **Latency does not matter at decode timescales.** For DRAM this is largely true: a step of 20–50 ms hides access latency. For
   NAND it fails, but on endurance and random read rate rather than latency:
   - Read disturb and endurance limit how much of a NAND tier can be read at every decode step. At 35 steps per second over five
     years, only 2–36 % of an SLC tier's contents can be read per step (`docs/nand_lifetime.md`). Weights and live KV, which are read
     in full every step, cannot live there.
   - A NAND tier for DeepSeek-V3.2's sparsely read latent KV gives 0.42–0.63× of the DRAM-only chassis at 128k. Per-command read
     overhead, not array read time, limits a channel [model, E09].
3. **Memory over CXL.** E23 tested serial attach (CXL Gen5 and a Gen6 bound, and OMI) as the primary memory of a DDR5 chassis
   with 8 chips × 12 channels. It saves die edge (14.4 against 60 mm per chip). At equal capacity Gen6 gives 2.61 against 3.05
   TB/s per chassis and keeps 0.77–0.78× the direct-attach design's tokens per four-year dollar [model]. A second memory type per
   chip for the KV cache scored 0.31 [E14]. CXL as a separate KV-capacity tier at long context was not tested.
4. **Split decode across a GPU and a chassis.** An attention-only chassis beside a B300 lost once the network ran at the B300's
   own collective efficiency [E21]. Expert offload failed its preregistered rule, with serial timing at 0.84–0.98× [E22]
   [model].

Custom DRAM dies on an organic package led the searches until E30 (0.61–0.65 steady). On real traffic they fell behind GDDR7,
0.475 against 0.582 on evaluator v5.3 [E33]. When widened, they failed reach or the 14 kW limit [E38].

## 7. What the searches found

The best design moved through four shapes (`docs/S4_explain_winners.md`):
1. 24 GDDR7 chips (hand design);
2. 16 chips on custom DRAM dies (E10–E30);
3. 32 commodity GDDR7 chips (E35);
4. nine chips with HBM, or with GDDR7 behind chiplets, per chip (E43–E44).

The searches added little once a shape was seeded: E35's best was +0.29 % over its seeds and E44's at most +2.7 %. The jumps
came from widening the design space, each time after an explanation of why the previous shape lost.

The final shape fits decode for a simple reason. Each compute chip holds enough bandwidth (7–14 TB/s) and capacity (144–192 GB,
6–8 stacks) to be its own attention group. Then:
- attention needs no cross-chip tensor parallelism;
- only the experts are spread;
- nine chips can use a cheap torus.

The score rises with memory bandwidth per compute chip [E43]. Compute per byte then trades model classes against each other
(steady, before speculation): 300 FLOP/byte gives R1 0.72 and Qwen3 0.93; 150 gives 0.57 and 1.41. Speculation favours the
higher setting.

Shipping accelerators use the same pattern of few large chips, each with several HBM stacks, on a direct-link torus. The stack
counts differ [vendor spec, E43 novelty check]:
- AWS Trainium2: 96 GiB HBM and 2.9 TB/s per chip, 2-D torus;
- Google Ironwood: 192 GB and 7.4 TB/s per chip, 3-D torus;
- Microsoft Maia 200: 216 GB HBM3E, direct links.

The one element not in shipping products is GDDR7 behind memory-interface chiplets. It needs:
- a chiplet edge of 1.6 mm per device, which is 1.9× the escape density AMD achieved on Navi 31;
- GDDR7 board reach beyond 32 devices per chip.

Both are estimates. The design loses on real DeepSeek-R1 and Qwen3 traffic (0.55, and 0.60–0.90) and beats the B300 only on
Llama against the calibrated reference (1.28–1.31).

## 8. Sensitivities

Each item states its basis.

**Memory price and seller's margin** (speculation basis) [model × sim, `results/PHASE7/spec_price.json`]:
- At HBM4's 2H26 price every Qwen3 HBM4 case clears the B300: 1.07–1.24 chat, 1.19–1.39 coding.
- At the 2027 price HBM4 breaks even with memory 8–39 % cheaper (chat) or within ±17 % (coding).
- For HBM4, a seller's margin of 0.27–0.47 (chat) or 0.42–0.56 (coding) also breaks even. The lower figure is the GPU-favourable
  end, and the project's rule is that a "chassis wins" claim must hold there. HBM3E needs 0.44 or below on coding and does not
  reach 1.0 on chat at the GPU-favourable end at any margin.
- HBM3E (today's price) breaks even on Qwen3 coding between 15 % cheaper and 35 % dearer memory.
- The chassis's margin of 0.5 is a merchant chip seller's. NVIDIA's company gross margin, near 0.75 in its public filings, is
  the reference for a GPU [estimate].

**Context** (speculation basis) [model × sim]:
- In the steady model the chassis gains with context: at 32k tokens in every design is at or above the B300 on Qwen3 at both
  ends of the range at α 0.6 (HBM4 1.03–1.20, HBM3E 1.19–1.39, GDDR7 behind chiplets 1.01–1.18).
- On the replayed long-conversation trace the gain is small (HBM4 0.99–1.16), because most requests in a long-context trace are
  still short (median 7.4k).

**Per-user speed** (no drafts; not redone with drafts):
- HBM4 on Qwen3 coding was flat from 35 to 75 tokens/s per user against the strongest simulated B300: 1.52 / 1.40 / 1.49 [E50].
- With the shared fixed time per layer at ±20 %, coding at 50 spanned 1.00–1.49; E50 found 35 tokens/s robust to it.
- 20 tokens/s per user was checked only for DeepSeek-R1 in the steady model (HBM3E 0.90, HBM4 0.67).
- On Llama with drafts, the speed matters less than the B300 reference [E63].

**Whole request with prefill on GPUs** (no drafts for Qwen3 and Llama; DeepSeek-R1 with multi-token prediction):
- Adding the prefill GPUs both sides need pulls every ratio toward 1.0, because the decode machine becomes a smaller share of
  the bill. HBM4 Qwen3 coding moves from 1.52 to 1.16–1.27, and DeepSeek-R1 to 0.92–0.97 [model, estimate,
  `results/PHASE7/whole_request.json`].
- The question asked was about the decode machine, so the verdicts above are decode-only. For a buyer of whole serving systems
  every difference is smaller.

**Newer GPUs** (no drafts; not redone): against a modelled HGX Rubin NVL8, the HBM4 chassis is 0.97 (0.64–1.31) on Qwen3 coding,
0.69 on chat and 0.36 on R1 [E48, model, estimate]. Drafts favour the GPU side (Section 4.2), so these would likely fall.

Timing matters here. An HBM4 chassis designed now would ship against Rubin, not the B300. The HBM3E design against the B300 is the
same-generation comparison.

## 9. What is not in the numbers

- **Design and software cost.** The chassis is priced as if its chips already existed. A new two-die accelerator needs:
  - chip design and masks at a leading-edge node, which public industry estimates put at several hundred million dollars
    [estimate];
  - a compiler and runtime;
  - serving software that reaches the central reading (Section 4.1).

  Together this is plausibly $300M to $1B [estimate]. At $300M over 5,000 chassis the design adds $60k per chassis, about
  20–27 % of the four-year cost, which lowers every ratio by about 17–21 % (the Qwen3 HBM range 0.77–1.16 becomes about 0.61–0.96). Over
  50,000 chassis it adds 2–3 % [estimate, arithmetic]. A hyperscaler building for itself pays this cost instead of the seller's margin. A merchant seller
  needs volume to recover it.
- **Supply.** HBM and interposer capacity at contract prices for a new buyer; assembly yield with 7–8 stacks per package beyond
  the 0.83–0.85 modelled.
- **Reliability, serviceability and software maturity over four years.**
- **Thermals.** 7–8 HBM stacks beside two logic dies are covered only by the perimeter and power rules.

## 10. Risks, ranked by how far each can move the answer

1. **The GPU's measured advantage over our model and whether chassis software can match it.** It decides DeepSeek-R1 (0.66 against
   1.02), spans ×1.166 on Qwen3, and decides Llama outright. Only measured B300 runs of Qwen3-235B and Llama-70B, and a chassis
   software stack, can close it.
2. **Draft acceptance on real traffic, and draft cost.** At α 0.5–0.7 the HBM cells span 0.74–1.38.
3. **Design cost and volume** (Section 9). Not in any ratio; it weighs against the chassis.
4. **Memory price year and seller's margin.** At a margin of 0.5, HBM4 at its 2H26 price clears the B300 on Qwen3. At its 2027
   price it needs a margin of 0.27–0.42 or below at the GPU-favourable end.
5. **Real-traffic factors.** They were measured without drafts, on layouts chosen at 8k tokens in, resolved to about ±2–3 %.
   Replay-rule changes have moved Qwen3 numbers by 5–10 %.
6. **GPU software age and precision.** January 2026 builds, and FP8 only on Qwen3 and Llama; both lean toward the chassis.
7. **Shared fixed per-layer time** (±20 %): leaves 35 tokens/s per user robust only.
8. **Model class.** "About even" holds only for grouped-query models.
9. **Density and newer GPUs.** Per box, per kW and per rack the B300 and NVL72 lead; Rubin ties at best before drafts.
10. **Commodity-memory and fabric estimates** (chiplet edge, board reach, links). The links pass channel checks on the longest
   routes [E40]; none of these is decisive.

## 11. If one were built anyway

1. **For grouped-query mixture-of-experts models:** HBM per chip, about nine chips with 6–8 stacks each, two logic dies and a 2-D
   torus.
   - HBM3E (300 FLOP/byte, $148k) and HBM4 (150 FLOP/byte, $205k) are within 3–8 % of each other on every replayed trace at
     α 0.6, and change order with acceptance, so neither is preferred.
   - HBM3E is the cheaper box at today's memory prices and the same-generation match for the B300.
   - HBM4 depends on which year's HBM4 price applies. Its re-sized 9 × 6-stack variant (Qwen3 1.02–1.07 at the Qwen end) is the
     general-purpose HBM4 option.
2. **For dense models:** HBM3E per chip leads in every Llama reading (1.65 calibrated, 0.93–1.01 bound).
3. **For DeepSeek-R1-class models: none,** unless chassis software reaches the GPU's best. Kimi K2, also latent attention, was
   scored only in the steady model (HBM4 1.04).
4. **Not recommended:** GDDR7 on the chip, a NAND KV tier, serial CXL attach as primary memory, custom flat DRAM. GDDR7 behind
   chiplets only for dense models, and it rests on two packaging estimates (Section 7).

Any of these is a variant of a shipping accelerator. Building one would test a pricing and software argument, not a new
architecture, and only a buyer that can recover the design cost over large volume should consider it.

## 12. What would settle the open points

- **Measured B300 runs** of Qwen3-235B and Llama-3.1-70B at 35–50 tokens/s per user, with and without speculative decoding, in
  FP8 and FP4. These would replace the borrowed factors, narrow Qwen3, and decide Llama.
- **Draft acceptance** for Qwen3-235B measured on the replayed traces.
- **Attention software maturity:** how close a non-NVIDIA accelerator's serving stack comes to TensorRT-LLM at large batch. This
  decides DeepSeek-R1.
- **A replay engine with pipelined layouts**, to settle the hand design [E36] and the 6 × 6 HBM4 design [E62].
- **Per-user speed, the newer GPU and whole-request cost** redone on the speculation basis (Section 8).

## Appendix A. Terms

| Term | Meaning |
|---|---|
| Decode | Generating output tokens one step at a time after the prompt is processed (prefill) |
| Latent attention (MLA) | DeepSeek's attention, which caches a compressed latent per token; needs more FLOPs per byte read |
| Grouped-query attention | Several query heads share one key/value head; standard in Qwen3 and Llama |
| Mixture of experts | Each token uses a few of many expert sub-networks; experts spread over chips exchange tokens (all-to-all) |
| KV cache | Per-sequence attention state read at every step; grows with context |
| Attention group | The chips that hold one copy of the attention weights and serve a set of sequences together |
| Collective | A cross-chip exchange (all-reduce, all-to-all) inside a step |
| Roofline knee | Compute per byte at which a step stops being memory-bound |
| FLOP per byte | Peak compute ÷ memory bandwidth of a chip |
| Speculative decoding; acceptance α | A draft head proposes tokens, the model checks them in one pass; α is the share kept |
| Steady | Our model at a fixed batch and fixed lengths, with no request mix |
| Real traffic; traffic factor | Replay of public request traces; factor = goodput on the trace ÷ steady throughput |
| Goodput | Highest throughput meeting the per-user speed and first-token limits |
| Length-matched | Steady ratio computed at the trace's own mean input and output lengths |
| GPU advantage (uplift) | Measured GPU throughput ÷ our model of it at the same speed (1.546 on DeepSeek-R1) |
| R1 end, Qwen end | Low and high end of a Qwen3 range: B300 with R1's or with the Qwen family's advantage |
| Seller's margin | (price − cost) ÷ price on compute chips and in-package memory |
| Four-year cost | Purchase price + provisioned kW × $6,297 (four years of electricity and facility) |
| Provisioned power | Power at full load with every energy input at its unfavourable value |
| Layout | How a model is split over chips: tensor parallel (each layer split), expert parallel (experts spread), data parallel (copies) |
| Mooncake, Alibaba Bailian traces | Public request logs (arrival times, prompt and output lengths) from Moonshot AI's Kimi service and Alibaba Cloud's Bailian (chat and coding) |
| OMI | Open Memory Interface, a serial DRAM attach used by IBM POWER |
| Multi-token prediction | DeepSeek's built-in draft head; the same mechanism as speculative decoding |
| InferenceX | SemiAnalysis's public benchmark of GPU inference runs |
| NVIDIA AI Simulate | NVIDIA's open-source serving simulator built from measured per-operation GPU latencies |
| OpenEvolve | Open-source evolutionary search in which a language model proposes program edits |
| Shapley decomposition | Splits a ratio into terms by averaging each term's effect over all orders of adding them |
| 2H26 | Second half of 2026 |

## Appendix B. Experiments cited

| Code | What it did |
|---|---|
| E01 | Calibrated the step model on public GPU runs |
| E03 | Added multi-token prediction on both sides for DeepSeek-R1; fitted α 0.71 |
| E06 | Recalibrated where the headline sits; corrected the B300 frontier to 45,281 tokens/s |
| E07 | Measured portable MLA attention kernels on H100 and L40S (launch-day software) |
| E08 | DeepSeek-V3.2 sparse attention at long context |
| E09 | NAND tier for sparse latent KV |
| E10, E14, E19, E35, E44 | OpenEvolve searches (E05 was the pilot) |
| E12 | AI Simulate against measured B300 runs |
| E13 | Replay method; chassis timing table within 0.5 % |
| E16 | Whole-model decode timing on one H100 NVL |
| E21, E22 | Split decode beside a B300 (attention-only, expert offload) |
| E23 | Serial memory attach (CXL, OMI) |
| E24–E27 | Sub-model checks (Ramulator, CACTI, LLMCompass, Chiplet Actuary) |
| E29, E30, E33, E38 | Custom DRAM dies: rules, split logic, traffic, wider dies |
| E36 | Hand design on real traffic |
| E37, E39, E40 | Direct fabrics; chassis layout; link-level channel checks |
| E41 | Rack level against GB300 NVL72 |
| E42 | Decomposition of the gap to the B300 |
| E43 | Memory per compute chip (HBM, GDDR7 behind chiplets) |
| E45–E47 | Qwen3 and Llama replays; B300 timed like the chassis |
| E48 | HGX Rubin sensitivity |
| E49–E51 | Replay rules (first-token limit), speed sensitivity |
| E52 | B300 reference calibrated on public Llama-70B runs |
| E53 | Speculative decoding on both sides for Qwen3 and Llama |
| E54 | Designs re-optimised for speculation (part A: re-score of known designs; part B: replay of the four that qualified) |
| E55–E60 | Which GPU advantage factor applies to Qwen3 (ruling E60: neither preferred) |
| E61 | gpt-oss-120b factor check (indeterminate) |
| E62 | Qwen3-matching designs (9 chips × 6 stacks; 6 chips × 6 stacks) on other models |
| E63–E65 | Llama at 50 tokens/s; Llama measured checks (SPEED-Bench pair, operating point) |
| E66 | Qwen3 on the full long-conversation trace |

## Appendix C. Files

- Synthesis: `experiments/PHASE7_synthesis.md`, latest sections from "After EXP53".
- Winners: `docs/S4_explain_winners.md`.
- Experiment notes: `experiments/EXPnn_*.md`. Results: `results/EXPnn/`, `results/PHASE7/`.
- Evaluator: `search/evaluator.py` (v5.7). Final designs: `search/seeds/v57/`; the GDDR7 chiplet variant is program 2ab1238e in
  E44.
- Prices: vault `assets/prices.csv`.
- Rulings, plan, log, registry: vault folder `20_Research/Decode_Chassis/`.
- Deck: https://claude.ai/artifact/GW1Hjvk5RQJesNuvdqcetg.
