# Can a decode-only chassis beat the GPU server? Final report

Draft 9, 2026-12-13 01:08 PT (Claude Opus 5.5, research session; Plan Phase 8), after five review rounds and a change-only review; rounds 4 and 5
both recommended acceptance with minor revisions, applied here; drafts 8–9 add the merchant-price check (E67) and the gap split (E68), both reviewed (each two fresh reviewers
and a number verifier; `docs/final_report_review/LEDGER.md`).
Draft 10, 2026-12-15 04:09 PT (Claude Opus 5.5, research session): adds Section 5.6 (Kamil's directions of 13 Dec: the CXL
near-memory chassis E71, the KV tier E72, packaging and space E73) and the real-height sentences in the Summary and 5.4;
the added text is under its own fresh review (ledger).
Draft 11, 2026-12-16 00:07 PT (Claude Opus 5.5, research session): E74 (per-user speed and whole request with drafts), the E73
basis fix (DeepSeek-V3.2 at 128k without the serving term) and addendum 2, and review round 6 (fresh Fable 5.2, "major revision",
text and rescaling only; `docs/final_report_review/round6_fable_2026-12-16.md`): every four-workload and rack GPU-favourable B300 reference is now the
monotone envelope (Decisions 16 Dec 00:05; the Llama-only bound figures in Sections 5.3, 8 and 11 omit its −2.5 %), rack numbers are given at both references, and the Qwen3 coding verdict names the
search's designs.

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
(Section 2.4). So the question becomes whether about two chassis (three to four on DeepSeek-R1), which also take two to four
times the space, cost less than one B300 for the same tokens. That is the per-dollar comparison below. With real packaging (E73) the best designs are not 10U but 4U
liquid-cooled boxes, as is a liquid B300 (their 1.25–1.4 kW packages are too hot for air at the mid 1.2 kW limit), and a 135 kW rack of them gives 0.32–0.38× the tokens of a
rack of ten liquid B300s and 0.33–0.39× a GB300 NVL72 rack at the GPU-favourable references (0.37–0.46× at the central ones;
Section 5.6) [model].

**Per dollar.** The measure is decode tokens per four-year dollar: purchase price plus four years of electricity and facility
cost at provisioned power. It is given as the chassis figure divided by the B300's, at 35 tokens/s per user. Both sides use
speculative decoding, and the chassis's chips and in-package memory are sold at a seller's margin of 0.5. The answer differs by
model. The one model with a measured B300 at the operating point, DeepSeek-R1, is the clearest loss. The answer also depends on
a property of the GPU we could not measure: how much faster its best software
runs than our model of it. The table shows two readings of that; a third, launch-day software, is given for DeepSeek-R1.

| Model served | Chassis software as modelled: mature, SGLang-class (central) | Chassis software matching the GPU's measured advantage (upper) | Verdict |
|---|---|---|---|
| DeepSeek-R1 (latent attention, mixture of experts) | HBM3E per chip 0.66, HBM4 per chip 0.59, GDDR7 behind chiplets 0.55, GDDR7 on the chip 0.47 | 1.02, 0.91, 0.85, 0.72 | **Loses** unless the chassis's attention software reaches the GPU's; then even at best. With launch-day kernels 0.21–0.42 |
| Qwen3-235B chat (grouped-query attention, mixture of experts) | HBM4 0.83–0.97, HBM3E 0.77–0.89; the search's HBM3E designs at 4U 0.72–0.94 | HBM4 1.28, HBM3E 1.18 | **Behind** as modelled |
| Qwen3-235B coding | HBM4 0.92–1.08, HBM3E 0.95–1.11; the search's HBM3E designs (E69/E70, 4U liquid packaging included) 0.89–1.16 (0.93 with drafts in the replay tables, where the B300's coding factor is predicted) | 1.43, 1.47 | **About even** as modelled for HBM3E (net reading 0.89–1.02); HBM4 behind on the net reading (0.82–0.92) |
| Qwen3-235B long conversation | HBM4 0.99–1.16, HBM3E 0.94–1.10 | 1.53, 1.45 | **Behind to about even** as modelled (net reading 0.88–0.99) |
| Llama-3.1-70B (dense) | HBM3E about 1.4–1.6, HBM4 about 0.94–1.17 [estimate] | HBM3E 1.65, HBM4 1.24 chat / 1.00 coding | **Open**: ahead as modelled for HBM3E (1.4–1.6 against the B300 calibrated on 132 public B200 Llama runs), but the B300 has no measured Llama run; if it had DeepSeek-R1's advantage, 0.93–1.01 for HBM3E (0.60–1.01 over designs; about 2.5 % lower on the monotone reference); HBM4 0.60–0.75 at that bound, about 0.94–1.17 central |

Sources: R1 [sim, E44 replay; ×1.546 in the upper column, model]; Qwen3 [model × sim; E53, E57, E66]; Llama [model × sim; E52,
E63]. The Qwen3 ranges in the central column span the GPU advantage itself, which is borrowed from either DeepSeek-R1 (×1.546)
or the Qwen family (×1.33). Neither is preferred (Section 4.1). In the upper column the borrowed factor cancels, because both
sides get it; the same numbers are what the chassis would score if the B300 had no advantage over our model on Qwen3, as on
Llama. The net reading takes the low end of each Qwen3 range at the public acceptance levels; that lean rests on one exploratory
experiment (E59) and the public acceptance figures (Section 5.2). The Llama B300 is calibrated on 132 public B200 Llama runs
(72 on TensorRT-LLM), which show no DeepSeek-like advantage (a residual of about 10 % remains on TensorRT-LLM at 2–4-way
tensor parallelism after the refit); that reference was set after a review, on readings labelled exploratory
(Section 3.4). No lower (launch-day software) reading was computed for Qwen3 or Llama; an immature chassis stack would lower
them (Section 3.2).

**What this means.**
1. **The original idea, many small chips on commodity memory, does not work.** Among designs that meet the 14 kW limit, they
   reach at most about half of the B300 per four-year dollar on real DeepSeek-R1 traffic (GDDR7 on the chip, 0.47) and 0.15–0.72
   in the steady model on the six other models scored. A chassis can match the B300's memory bandwidth but turns it into far
   fewer tokens. A NAND tier for the KV cache, memory over CXL as the primary memory at equal capacity, and custom DRAM dies each
   made the design worse (Section 6); CXL as a separate KV-capacity tier was not tested. Commodity GDDR7 on nine large chips
   behind interface chiplets does beat the B300 on Llama against the calibrated reference (1.28–1.31), but HBM3E dominates it
   there and it rests on an unproven chiplet edge density.
2. **What comes closest is a GPU-like shape.** It uses about nine large compute chips, each with 7–8 HBM stacks on an interposer,
   joined by a 2-D torus of direct links. Hyperscaler accelerators already ship this pattern of few large HBM chips on direct-link
   tori (Section 7). HBM per chip entered the design space by hand, after an analysis of why small chips lose; the searches then
   confirmed it as the best shape found. They did not find a new kind of memory or system.
3. **That shape's case is a pricing case, not an architectural one.** It is two full-size boxes, each with about half the B300's
   throughput, sold at the builder's margin of 0.5 (below a merchant's 0.6–0.75, experiment 67) against one B300 carrying NVIDIA's. On grouped-query mixture-of-experts models it is
   behind to about even per dollar as modelled. It moves clearly ahead only if its software matches the B300's best (1.2–1.5×).
   Cheaper memory alone is a weaker lever: at HBM4's 2H26 price it reaches 1.07–1.39, but that pairs a 2026 memory price with a
   chip that would ship in 2027–28. A seller's margin of at most 0.27 (chat) or 0.42 (coding) for the HBM4 design would also
   break even at the GPU-favourable end (Section 8).

   In price terms, the chassis's compute package with its HBM must sell for at most about $9k–13k (HBM3E, 192 GB, 8.2 TB/s) or
   $14k–18k (HBM4, 168 GB, 14.3 TB/s) for Qwen3 coding to break even, against about $10k and $16k assumed. Merchant HBM accelerators
   sell for more: AMD's MI355X, with the same 8 TB/s of HBM3E, sells for about $25k–31k (public analyst estimates), so a merchant
   priced like AMD today would take a margin of about 0.6–0.75, which lowers the HBM3E ratios by 10–32 % (Qwen3 coding to
   0.65–1.00). Volume buyers have reportedly paid near cost plus 0.5 (Microsoft's ~$10k MI300X). Who sells the chassis to whom
   therefore decides the per-dollar answer (Section 2.3) [E67].

   Three things not in these numbers weigh against the chassis. First, any chassis designed now would ship against Rubin, not the
   B300: without speculation the HBM4 chassis scored 1.52 against the B300 but 0.97 (0.64–1.31) against Rubin at 2027 memory
   prices on Qwen3 coding. With drafts on both sides the cut is smaller, about 10–25 %, because Rubin's 250–288 GB then fills
   before its speed limit: HBM4 0.91–0.97 on Qwen3 coding and 0.73–0.83 on chat against Rubin, HBM3E 0.94–1.00 on coding (Section 8). Second, GPU software from January 2026: newer builds would raise the B300, by an unverified 10–20 % against the chassis
   on E06's evidence. Third, FP4 on Qwen3 and Llama, which was not compared. Design
   cost is not a fourth: a merchant's 0.5 margin would cover a $300M design after about 4,000–6,000 HBM chassis, with nothing left
   for profit, and a hyperscaler paying build cost plus a $300M design over 5,000 chassis, and buying its B300s near the low price,
   lands within about −9 % to +7 % of these ratios for the HBM designs; a $1B design would lower them by 30–40 % (Section 9).
4. **Rack level** (GB300 NVL72): the same in kind per dollar. At the mid rack price DeepSeek-R1 reaches 0.66 and Qwen3 HBM4
   0.86–1.12 as modelled (about 5 % lower on E73's NVL72 basis, Section 5.4). A 135 kW rack of the best 4U chassis gives 0.38–0.39× the NVL72 rack's tokens over four workloads and
   0.84–0.85× its tokens per four-year dollar at the GPU-favourable references, 0.97–0.99× if the B300's Qwen3 advantage is the Qwen family's ×1.33 and its Llama reference is calibrated on
   Llama (on Qwen3 the net reading leans to the first figure), before replay; 0.77–0.86 with E70's Qwen3 traffic factors (Section 5.6).
5. **For a buyer of whole serving systems the stakes are smaller.** Counting the prefill GPUs both sides need moves every ratio
   toward 1.0, because decode is only part of the bill. On the DeepSeek-R1 trace (11.5k tokens in, 270 out) the prefill GPUs cost
   7–15× the decode machine, so the HBM3E design moves from 0.65 to 0.93–0.97; on Qwen3 coding, with drafts on both sides, they cost 1.1–3.1× (Section 8).

**How far to trust this.** Every chassis number comes from our analytical model. Its error depends on the regime: median errors of 7–18 % on
held-out public GPU runs, 1.546× too slow against the measured B300 at the operating point on DeepSeek-R1, and faster than every
step we measured on our own H100 runs with vLLM at small batch (median errors 46–53 %). It assumes the chassis pays the
same fixed per-layer time as a GPU and runs mature, SGLang-class software, which a new chip would not have at launch (Section 3);
the Qwen3 verdict turns on 5–20 %. The GPU's 1.546× advantage was measured at 8k tokens in and applied at other lengths
unchecked (Section 4.1). Speculative decoding decides Qwen3 (it turned a
1.5× chassis lead into "behind to about even"), and our draft model over-credits the one measured pair we have by 17–26 %, in a
direction for the ratio that is not known (Section 4.2).
The traffic adjustments were measured without speculative decoding, except E70's check on the search's HBM3E designs on
Qwen3, which moved them by 1–6 %. The chassis's HBM is scored at a memory efficiency of 0.62 against the B300's fitted 0.76;
equal values would raise the HBM3E ratios by up to ×1.09–1.20 (an upper bound, because 0.76 absorbs other model errors;
Section 5.2), which is as large as the Qwen3 range itself. The Qwen3 range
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
- Price $425k (low $400k, high $500k) [estimate, public quotes, `assets/prices.csv`]. A hyperscaler buying at volume may pay
  nearer the low price.
- Energy and facility at 14 kW: $6,297 per kW over four years, made up of electricity $3,364 and facility $2,933 [estimate].
- Four-year cost $513k at mid inputs. At the low and high B300 price every per-dollar ratio moves by ×0.95 and ×1.15 (per-box and per-kW ratios do not).

Its decode throughput is the better of its measured frontier and our model:
- **DeepSeek-R1** (FP4, 8k tokens in / 1k out, 35 tokens/s per user, multi-token prediction): 45,281 tokens/s per server, from
  public InferenceX disaggregated runs with January 2026 TensorRT-LLM builds [measured; E06 corrected the length basis].
- **Qwen3-235B and Llama-3.1-70B**: no B300 run exists. The baseline is our step model with a measured advantage factor borrowed
  from the nearest model that has runs (Section 4.1).
- **Precision:** both sides run the same precision per model. On DeepSeek-R1 both run FP4 weights and FP4 compute (the chassis at
  twice its FP8 rate). Qwen3 and Llama run FP8 on both sides, because the public runs that calibrate those models are FP8. The
  chassis's compute per byte is quoted at FP8 (150–300 FLOP per byte; B300 about 560). FP4 on Qwen3 and Llama was not compared;
    it would likely favour the GPU, whose FP4 rate is about 1,690 FLOP per byte. Blackwell Ultra runs FP4 at three times its
  FP8 rate; the chassis is modelled at twice, as on B200-class parts [model assumption].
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

A chassis is one 10U enclosure. It must stay under 14 kW with every energy input at its unfavourable value. E73 later sized the
leaders at 4U liquid, the same as a liquid HGX B300, so per-box ratios are unchanged; per-dollar ratios fall 4–5 % with the packaging costs, and per-rack figures are in Section 5.6.

The design space (`search/evaluator.py`) covers:
- the number and size of compute chips, and compute per byte;
- memory type and attach: DDR5 RDIMM (up to 8,000 MT/s; MRDIMM was not modelled), LPDDR5X, GDDR7 on the chip or behind memory-interface chiplets, custom DRAM dies on
  an organic package, HBM3E and HBM4 on an interposer, memory over CXL, a NAND tier;
- split logic dies, the fabric (switched, torus, mesh, full mesh) and link rates. The final designs use 64 lanes of 112G SerDes per
  chip: 0.9 TB/s raw and 0.8 TB/s of payload per direction in the model, about 0.9× NVLink 5's 0.9 TB/s per direction (1.8 TB/s
  both ways) per GPU.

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

The final designs hold less memory than the B300 (1.5–1.7 TB against 2.1–2.3 TB). Total capacity per box was not what the searches
traded for; memory bandwidth per compute chip was (Section 7). Under speculation, capacity per unit of bandwidth does limit the
batch (Section 5.2). "GDDR7 on the chip" below is the commodity search leader,
32 chips × 16 GDDR7 devices; the earlier hand design had 24 chips × 16 devices.

### 2.3 What the prices contain

**Seller's margin** m is (price − cost) ÷ price, applied to the compute chips and to the memory in their package. At m = 0.5
the buyer pays twice build cost, and that includes doubling the memory's contract price, as a GPU vendor does when it sells HBM
inside its module. Board-mounted memory (GDDR7) is charged at its contract price without margin. A system integrator's markup of 13 % then applies
to the whole bill [estimate from public integrator and ODM gross margins].

The purchase price breaks down as follows [model, `search/evaluator.py` `build_design`, mid inputs]:

| Part | HBM3E design | HBM4 design | GDDR7 chiplet design |
|---|---|---|---|
| Compute chips: two logic dies each (about 410–440 mm² apiece in the HBM designs, die-to-die area included; N4/N5 wafer at $18.5k) on an interposer (about $0.36 per mm², about 2,200 mm²), margin included | $29k | $27k | $72k (incl. the memory-interface chiplets) |
| Memory: HBM at price × 2 (margin) ÷ package assembly yield (0.83 / 0.85); GDDR7 at price | $62k ($15/GB HBM3E) | $114k ($32/GB HBM4) | $26k ($15/GB GDDR7) |
| Fabric (SerDes cables and connectors) | $9k | $9k | $9k |
| Host CPU, NICs | $20k | $20k | $20k |
| Boards, power and cooling, mechanical | $10k | $10k | $12k |
| Bill of materials | $131k | $181k | $139k |
| Price (× 1.13 integrator markup) | $148k | $205k | $157k |

Each compute package costs about $1.6k to build. Doubling that would add about 15 % to the HBM3E design's four-year cost, and
doubling the boards, power and mechanical line about 5 % [model, arithmetic]. Compute density is the model's input of 2.5–5.3
(mid 4.0) FP8 TFLOP/s per mm² of tensor array, inside the sourced envelope of 2.43–5.39 for a whole compute die; the die-area
tools tried (Section 3.2) were not admitted. Over the low and high price inputs the purchase prices span $97k–234k (HBM3E) and
$104k–317k (HBM4). The implied selling price is about $10k per accelerator with 192 GB of HBM3E (about $5.1k to build) and
$16k with 168 GB of HBM4 (about $7.9k). The break-even prices follow from the margins in Section 8: for Qwen3 coding at most about
$9k–13k (HBM3E) and $14k–18k (HBM4); for Qwen3 chat about $11k–15k (HBM4), and HBM3E only at the Qwen end. Public prices of merchant HBM
accelerators [E67; press reports of analyst estimates, Intel list prices]: AMD MI300X about $10k–15k (5.3 TB/s), MI325X $10k–20k
(6 TB/s, unsourced range), MI355X $25k–31k (8 TB/s); Intel Gaudi 3 $15.6k per accelerator as a kit of eight on a baseboard
(3.7 TB/s). Per TB/s of HBM bandwidth that is about $1,700–3,900 (median $2,500) against $1,100–1,250 assumed for the chassis. By
the preregistered rule (price per TB/s) the HBM3E accelerator would sell at a margin of 0.75; every alternative reading (the low
end, a per-TB/s and per-GB mix, Microsoft's reported MI300X price, AMD's estimated margin on MI355X) gives 0.6–0.7. Over 0.6–0.75
the HBM3E ratios fall by 10–32 %: DeepSeek-R1 0.45–0.59, Qwen3 chat 0.52–0.80, coding 0.65–1.00, Llama chat 1.13–1.48 against the
calibrated B300. The HBM4 case cannot be tested: no merchant HBM4 part has a public price, and per GB the HBM4 accelerator is
already priced above merchant parts. The AMD figures are secondhand and only about two of them are independent.

Memory prices are dated in `assets/prices.csv`. HBM3E $15/GB is the model's mid estimate from several 2026 reports (the press contract figure is
$12.4/GB, so $15 slightly favours the GPU). GDDR7's $15/GB (range $10–23) comes from different sources, press reports of 2026 part
prices during the DRAM price surge; that the two land at the same price per GB is a coincidence of those sources [estimate]. HBM4 $32/GB is the press-reported 2027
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
| Qwen3 long conversation, HBM4 | 0.99–1.16 | 0.56–0.66 | 0.58–0.68 |
| Llama-70B chat, HBM3E per chip (calibrated B300; chassis with TensorRT-LLM-class overheads, the Summary's upper reading) | 1.65 | 0.72 | 0.83 |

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
   binds there and gives the same result as no TTFT limit, for both machines [E66; the rule was changed before any chassis run].

   Throughput on traffic ÷ throughput in the steady model is each machine's traffic factor. A published ratio is the steady ratio
   at the trace's own lengths × (chassis factor ÷ B300 factor).

   The B300 is also timed by our own table, like the chassis, and the better of the two B300 factors is kept [E47]. On coding
   traffic the table B300 loses less than AI Simulate's (0.846 against 0.794), so its factor was used, which cut HBM4 from 1.62 to
   1.52 (without speculation). On chat the table B300 loses more (0.788 against 0.836), so AI Simulate's factor was kept. On the
   conversation trace the table factor (0.800 against 0.757) cut the chassis by 5 %. The rule always favours the GPU.

   The traffic factors were measured without speculative decoding, on layouts chosen at 8k tokens in, and are multiplied onto
   ratios computed with it. Speculation changes the batch and the step time on both machines, so its effect on the traffic
   adjustment could differ between them. E70 measured it only for the search's HBM3E designs on Qwen3 (factors with drafts in
   the tables: chassis ÷ B300 0.976–0.991 on chat; the coding B300 cell is capacity-bound and unqualified).

### 3.2 Checks against measurements and other tools

- **AI Simulate against measured B300 runs:** 13 runs with SGLang, median error 5.6 % (ours 12 %). Against TensorRT-LLM at large
  batch, AI Simulate's step times are 8–30 % longer than measured (27–30 % at the two largest batches) and our model's about 40 %
  longer, on three points at batch 247–1,809 [sim, measured; E12]. At the operating point the measured frontier is 1.546× our model's throughput (Section 4.1).
- **Our frozen model on one H100 NVL with vLLM:** it failed a whole-model check, with 53 % and 46 % median error on two small Qwen3
  models against a 15 % limit [measured, E16]. Every prediction was faster than measured; the dense
  model reached only 23–32 % of its specification bandwidth at batch 1–16. This is a small-batch regime on an older vLLM, far from
  the large-batch operating point where the model was calibrated, so it does not contradict the fit to SGLang runs there; it shows
    how far an untuned stack can fall. The held-out GB300
  runs behind the 7 % median span many batch sizes; the median hides the large-batch TensorRT-LLM points where the gap sits.
- **Decode on commodity DDR5 (one two-socket EPYC 9334 server, llama.cpp on the CPU):** a plain streaming read reaches 0.63 of the
  DDR5-4800 specification; batch-1 decode of a dense 8B model reaches 0.46 (0.74 of what the memory delivers) and falls with batch
  (0.25 at batch 8), because 32 cores run out of compute [measured, E75, two repeats within 5 %]. Under its preregistered rule the
  chassis's 0.62 is optimistic for commodity memory with this software; a CPU is not a chassis chip, so nothing was recalibrated.
- **No lower reading for grouped-query models:** E07 measured only latent-attention kernels, so no launch-day reading was computed
  for Qwen3 or Llama.
- **Replay layouts:** AI Simulate replays only single-stage layouts. The final designs were replayed in their best single-stage
  layout; a design whose best layout pipelines over chips (the 6-chip × 6-stack HBM4 variant, the hand design) could not be. The model assumes software at least as efficient as the GPU frameworks it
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
Each run had a preregistered budget (six runs, E05 to E44, and E69's speculation-aware run). Grids complemented them: 54,336 designs in E43, and 32,585 feasible
designs re-scored on evaluator v5.7 for the Pareto front.

Three times the leading design exploited a physical limit the evaluator lacked:
- the read bandwidth one memory die can deliver [E10];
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

E57, E59 and E60 set the Qwen3 range; E52 and E63–E65 set the Llama reference, which changed after a review in the chassis's
favour (with speculation, from 0.60–1.01 with R1's factor to 1.0–1.65 with the calibrated model).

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
- It was measured at 8k tokens in and 1k out and applied unchanged at other lengths (the replay traces, 128k). That was not
  checked, and NVIDIA's simulator, which also misses most of the factor at 8k, cannot settle it (E12). If the factor shrinks at long
  context, the long-context results understate the chassis; if it grows, they overstate it.

How the chassis is treated:
- **Central reading:** the chassis's software is the step model at GPU-equal overheads. That is SGLang-class software, neither
  launch-day nor TensorRT-LLM-class.
- **Upper reading:** the chassis gets the same 1.546×. Both readings are shown because the gap's mechanism is unproven. On DeepSeek-R1 this
  lifts the HBM3E design from 0.66 to 1.02. It assumes the gain is software that transfers; if it relies on spare compute, a chassis
  at 150–300 FLOP per byte would get less of it.
- **Lower reading:** a new chip at launch, with portable attention kernels at E07's measured 0.25–0.51× of the best. On
  DeepSeek-R1 the HBM3E design falls to 0.25–0.42, and HBM4 to 0.21–0.36 [model, held-out launch-day case of the evaluator,
  scaled to the replayed value].

E07 measured only latent-attention kernels; mature portable kernels exist for grouped-query attention.

Qwen3-235B and Llama-70B have no B300 runs, so the B300 reference borrows a factor:
- **Qwen3:** the factor is either DeepSeek-R1's 1.546 or the Qwen family's own 1.33. The Qwen factor comes from one speculative
  Qwen3.5 run on GB300 in its measured layout [E57]. A later check found that Qwen3.5's recurrent layers, which Qwen3 lacks,
  depress that run's speculation gain [E59]. Meanwhile R1's factor over-credits Llama by 1.35–1.49× [E52].
  - An independent review concluded that neither is preferred [E60]. The central Qwen3 numbers are therefore ranges: the low end with
    R1's factor, the high end ×1.166 (1.546 ÷ 1.326).
  - E59 says the Qwen family's 1.33 is depressed by Qwen3.5's recurrent layers, so Qwen3's own factor is likely higher than
    1.33, toward R1's: it favours the low end.
  - A factor near 1.0, as on Llama, was not put in the range because the Qwen family's plain runs do show an advantage (1.60, close
    to R1's 1.55) [E60]; that case equals the upper column.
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
This is why speculation on both sides moved Qwen3 HBM4 on coding traffic from 1.52 to 0.92 (both at the R1 end).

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
closes. On the conversation trace the Qwen end is held at ×1.166, so its range does not close at α 0.5.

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
correction was applied, because it is not known where the error sits. Its direction for the ratio is unknown. If it sits only
in the GPU's gain, the B300 reference is too strong and the published ratios understate the chassis. If the cause is draft cost
underestimated on both sides (the measured draft step cost 1.32–1.35× a plain step), the compute-short chassis likely loses more.
Either way it could move the Qwen3 verdict by as much as its whole range.

## 5. Evidence by model

### 5.1 DeepSeek-R1 (latent attention): loses as modelled

| Design | Real traffic | Trace lengths matched | Steady at 8k in | Steady at 128k in | Software matching (×1.546) | Launch-day kernels |
|---|---|---|---|---|---|---|
| HBM3E per chip | 0.661 | 0.65 | 0.72 | 0.86 | 1.02 | 0.25–0.42 |
| HBM4 per chip | 0.586 | 0.59 | 0.57 | 0.70 | 0.91 | 0.21–0.36 |
| GDDR7 behind chiplets | 0.550 | 0.54 | 0.53 | 0.67 | 0.85 | n/a |
| GDDR7 on the chip | 0.469 | n/a | 0.35 | 0.58 | 0.72 | n/a |

All per four-year dollar, margin 0.5. Real traffic is from replays of the final designs on public Mooncake windows (9–14k tokens
in) [sim, E44]. The steady columns include the evaluator's analytic charge for the busiest attention group; the real-traffic column
replaces it with the replay. For the 32-chip design that charge is large (0.45 without it, 0.35 with it), which is why its
real-traffic value is above its steady one. Three digits are kept here only to match the source files; the model's own error is 7–18 %.

Memory price and margin:
- Cheaper memory does not rescue R1. HBM4 would need memory at 7 % of its evaluator price; the other designs do not reach 1.0 at
  any memory price tested (2–400 % of the evaluator's).
- No seller's margin at or above zero reaches 1.0 for any design [model, `results/PHASE7/spec_price.json`].
- So on DeepSeek-R1 the chassis loses unless its attention software matches TensorRT-LLM's best on Blackwell. Even then it is at
  best even (1.02).

The original hand design [E06, E36]: 24 chips × 16 GDDR7.
- 1.01× per purchase dollar in the steady model, but 0.88× with the switch tray it needs and 0.71× per four-year dollar.
- It draws 17.1 kW at unfavourable inputs, against the 14 kW limit.
- On traffic, 0.86–1.1× per purchase dollar (no four-year figure was computed), not settled.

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

### 5.2 Qwen3-235B (grouped-query mixture of experts): behind to about even as modelled

Chassis ÷ B300 per four-year dollar, speculation on both sides, α 0.6. Ranges run over the borrowed GPU factor [model × sim]:

| Trace | HBM4 per chip | HBM3E per chip | GDDR7 behind chiplets | With matching software (HBM4 / HBM3E) |
|---|---|---|---|---|
| Alibaba Bailian chat (2.2k in) | 0.83–0.97 | 0.77–0.89 | 0.60–0.70 | 1.28 / 1.18 |
| Alibaba Bailian coding (5.8k in) | 0.92–1.08 | 0.95–1.11 | 0.74–0.86 | 1.43 / 1.47 |
| Mooncake conversation, full trace (12.4k in, 12,020 requests) | 0.99–1.16 | 0.94–1.10 | 0.78–0.90 | 1.53 / 1.45 |

Sources: E53 × E57; conversation E66.

Reading the table:
- On chat the chassis is behind at both ends of the range. On coding and long conversation the range straddles 1.0.
- At α 0.6 the two HBM designs are within 3–8 % of each other (unrounded values). They change order with the trace and with acceptance (near α 0.67
  on the conversation trace), and at other acceptances they differ by up to about a quarter. Neither is preferred.
- Both stated leanings (Qwen3's own GPU advantage likely nearer R1's, from the exploratory E59; acceptance likely above 0.6,
  from public benchmarks) point to the low end of the ranges. On that net reading, at the R1 end with α 0.6–0.8: HBM4 is behind
  (chat 0.66–0.83, coding 0.82–0.92, long conversation 0.88–0.99 at α 0.6–0.7), HBM3E on coding stays about even (0.95–1.02),
  on chat is behind (0.73–0.77) and on long conversation slightly behind (0.90–0.94). The draft-model error (Section
  4.2) has an unknown direction and could cut either way. This net reading is what the Summary's verdicts state.
- GDDR7 behind chiplets loses on every trace.

Re-scoring the existing designs under speculation found nothing much better:
- None of 10,516 known designs reaches 1.0 on both Bailian traces at the R1 end (best 0.91 / 0.94) [E54 part A]. No search had then
    been run with speculation in its objective (E69 later ran one; Section 7). The design space allowed 10–2,000 FLOP per byte and 36 GB HBM4 stacks; the re-scored
  designs spanned 125–560 FLOP per byte, HBM4 peaked at 175–200, HBM3E at 250, and no family gained beyond 300. The best re-scored design is within about 10 % of the
  final ones (HBM4 0.91 / 0.94 against 0.83 / 0.92 at the R1 end).
- A re-sized HBM4 design with 9 chips × 6 stacks reaches 1.02–1.07 at the Qwen end only [E54 B].

**Combined uncertainty.** The central range carries only the borrowed factor. Other spans add to it:
- acceptance with the borrowed factor (Section 4.2): 0.74–1.38 at α 0.5–0.7, down to 0.66 at α 0.8;
- the B300 price: ×0.95–1.15;
- replay rules: 5–10 % on past changes;
- the shared fixed time per layer: ±20 % gave a coding span of 1.00–1.49 at 50 tokens/s without speculation; its effect on the
  speculation basis was not computed.

Acceptance with the borrowed factor spans 0.66–1.38. (the top at α 0.7; the Qwen end at α 0.8 was not computed). With the B300 price, roughly 0.63–1.6, and wider again with the replay terms (the spans are
multiplied at their extremes, which overstates a combined band). "About even" means that this evidence does not separate the
chassis from the B300 on Qwen3 coding and long conversation; it does not mean a measured tie. On chat the chassis is behind.

**Where the bandwidth goes.** The HBM designs have more memory bandwidth than the B300 (74–129 against 64 TB/s) but deliver
0.42–0.61× its Qwen3 coding tokens, about 0.26–0.42× its tokens per TB/s. A term-by-term split in the step model (swapping the
B300's value into the chassis for each term, Shapley shares of the log gap, speculation on both sides) [model, E68, reviewed]:
- **HBM3E** (the split reproduces the B300 model within 3–9 %): the GPU's measured software factor (×1.55, 43 % of the gap); nine
  chips on a torus against eight on a switch (×1.33, 28 %: expert groups of 3 make each chip read a third more expert weights per
  step, and the torus exchange is slower); the memory-efficiency assumption (×1.19, 17 %, an upper bound, below); compute per byte
  (×1.14, 13 %). It is not short of memory capacity, and fabric bandwidth never binds.
- **HBM4:** compute per byte (×1.44) and chip count / topology (×1.30) are the real hardware terms. Capacity helps only on coding
  and only modestly within the HBM4 envelope (36 GB stacks, ×1.18); a larger swap pushes chips beyond 250 GB, which no HBM4 package
  in the envelope holds.
- Compute per byte matters because of speculation: without drafts the swap is worth ×1.00 (HBM3E) and ×1.04–1.17 (HBM4).
- On DeepSeek-R1 compute per byte dominates (×1.68 HBM3E, ×2.90 HBM4).
- Memory efficiency: the chassis's HBM is scored at the evaluator's reference 0.62, the B300's at its fitted 0.76; giving the chassis
  the B300's value raises the HBM3E ratios by ×1.09–1.20 and HBM4 by ×1.03–1.08. Because 0.76 is a fitted value that absorbs other
  model errors, this is an upper-bound sensitivity that leans toward the chassis, not a correction (as reported in E43).

Expert load imbalance is modelled only through the expected number of distinct experts touched; hot-expert skew on real traffic
is not.

### 5.3 Llama-3.1-70B (dense): open

At 35 tokens/s per user, drafts on both sides, against the Llama-calibrated B300 [model × sim; E52, E53]:

| Design | Chat | Coding | If the B300 had R1's advantage (chat / coding) |
|---|---|---|---|
| HBM3E per chip | 1.65 | 1.65 | 1.01 / 0.93 |
| HBM4 per chip | 1.24 | 1.00 | 0.75 / 0.60 |
| GDDR7 behind chiplets | 1.28 | 1.31 | 0.73 / 0.75 |

The two readings differ by more than the factor 1.546, because they also differ on the chassis side. The calibrated reading
(the upper column in the Summary) puts both machines at the overheads refitted on TensorRT-LLM Llama runs (35.6 µs per layer), so
the chassis gets TensorRT-LLM-class fixed overheads, unlike on DeepSeek-R1. The bound uses that refit × 1.546 for the B300 and keeps the chassis at
the older 53 µs per layer [E52, E63]. Keeping the chassis at 53 µs against the calibrated B300 lowered the Llama ratios by 5–13 %
for HBM3E and 5–6 % for HBM4 before speculation [E52], which would put HBM3E at about 1.4–1.6 and HBM4 at about 0.94–1.17
[estimate]; that is the Summary's central Llama reading. At 50 tokens/s per user: HBM3E 1.64 / 1.63 against
0.81 / 0.75, HBM4 1.27 / 1.09 against 0.72 / 0.62 [E63]. The HBM3E design is the strongest chassis result in the project.

It stays "open" rather than "won" for these reasons:
- The public Llama data are B200 and from aggregated serving, not a B300 at the operating point.
- Llama's acceptance (0.708) is an estimate, and our draft path over-credits one measured Llama pair by 1.17–1.26× (Section 4.2).
- The B300 reference has no measured Llama run.

### 5.4 Rack level (GB300 NVL72)

DeepSeek-R1 (central): 0.62–0.79 (HBM3E), 0.55–0.70, 0.52–0.66 and 0.44–0.56 of an NVL72 rack per four-year dollar, over the
rack's price range [model, measured; `results/PHASE7/rack_carryover.json`].

Qwen3 with speculation, carried over through the B300 ÷ GB300 ratio on Qwen3 in NVIDIA's TensorRT-LLM 1.2.1 performance tables:
HBM4 per chip 0.86–1.00 on chat and 0.96–1.12 on coding at the mid rack price (0.81–1.34 over the rack's price range) [model × sim, `results/PHASE7/rack_qwen3_spec.json`]. This assumes the NVL72 gains from
drafts as the B300 does. It also takes the NVL72 as 4 % behind the B300 per four-year dollar on Qwen3 (NVIDIA's
TensorRT-LLM tables, `rack_qwen3_spec.json`: B300 ÷ NVL72 1.039 at mid); E73's rack basis (Section 5.6: EXP41's GB300 ÷ B300
per GPU, 1.07 on Qwen3) puts it 1 % ahead (0.986), which would lower these Qwen3 figures by about 5 % (round-6 review finding 10;
not unified).

Floor space, on the earlier 10U assumption: four 10U chassis fit a 48U rack. They cost 0.24× an NVL72 rack over four years ($1.16M against $4.85M for HBM4).
At 0.86–1.12 per dollar they deliver about 0.21–0.27× the rack's Qwen3 tokens, or 0.52–0.67× per kW (55 kW against 135 kW)
[model, arithmetic]. With real heights and the NVL72's power (E73, Section 5.6), nine 4U liquid HBM3E boxes fill a 135 kW rack and give
0.38× its tokens and 0.84× its tokens per four-year dollar at the GPU-favourable references (0.44× and 0.97× at the central
ones; HBM3E torus, four-workload mean, drafts on both sides, before replay;
this supersedes the 10U figure).

### 5.5 Other workloads (steady model only, no replays)

| Workload | HBM3E | HBM4 | GDDR7 behind chiplets | GDDR7 on the chip | Notes |
|---|---|---|---|---|---|
| DeepSeek-V3.2 at 128k (sparse attention; in the search set) | 0.96 | 0.73 | 0.80 | 0.52 | |
| Kimi K2 (latent attention; held out) | 0.54 | 1.04 | 0.29 | 0.15 | 64 attention heads against DeepSeek's 128, so less attention compute per byte, may explain why HBM4 does better; Kimi K2 also has no built-in draft head [estimate] |
| gpt-oss-120b (held out) | 1.19 | 1.35 | 0.98 | 0.72 | |
| Qwen3.5-397B (held out) | 0.90 | 1.19 | 0.71 | 0.37 | Its B300 reference later fell 6.7 %, which would raise these by about 7 % [E56] |
| Qwen3-235B, Llama-70B, steady | 0.93, 1.07 | 1.41, 1.58 | 0.70, 0.89 | 0.36, 0.47 | Before speculation, with the B300 carrying R1's factor (the evaluator's reference, before E52); replayed values with speculation are in Sections 5.2–5.3 |

All rows except DeepSeek-V3.2 (which, like DeepSeek-R1, has multi-token prediction on both sides) are on the basis without
speculation, and would likely fall with it, as Qwen3 HBM4 fell from 1.41 steady to 0.83–0.92 replayed at the R1 end on chat and coding
(Kimi K2, with no draft head, was scored without speculation on both sides) [model, `results/PHASE7/sensitivity.json`]. They carry the same borrowed-factor question
as Qwen3 [E61] and were never replayed.

The early GDDR7 hand design reached 1.03 per four-year dollar on DeepSeek-V3.2 at 128k [E08]. That was on an early evaluator,
before the switch-tray and power rules it fails.

### 5.6 Kamil's directions of 13 Dec: CXL near-memory, packaging and space

Two further questions were asked on 13 Dec; each was preregistered and reviewed by a fresh agent.

**A CPU-less box of CXL memory expanders with compute near the memory (E71).** Many CXL memory devices with a compute die
(presenting as Type-2 accelerators so they can exchange data without a host), each with LPDDR5X, joined by a CXL or PCIe 6 switch or directly, with no host CPU in the box. Best 0.48× the B300 per
four-year dollar with drafts on both sides, about 0.4 with full switch costs (PCIe 6 switch ports at about $22.5 per lane,
retimers, protocol efficiency), and 0.16–0.23× its tokens per box; every best design fails the unfavourable-inputs check:
**refuted** [model, `results/EXP71/`]. The one finding that carries over is removing the host: with a real PCIe root and one
front-end server shared by four boxes, the HBM3E 9-chip torus comes to about parity before packaging (0.99 with a real PCIe
root on the monotone B300 reference; about 0.91–0.97 if the B300 is also bought with a lean host; not replayed); with E73's 4U liquid packaging the same route gives 0.93 (torus) and 0.95 (full mesh) per four-year
dollar, and 0.86–0.98 after E70's replayed Qwen3 traffic factors, so it does not survive packaging and replay as "about parity"
(E73 addendum 2; not reviewed).

**The same box as a KV and attention tier beside a B300 (E72).** The B300 keeps the weights; N boxes hold the KV cache and run
attention (the E21 split). It passes its rule only for Llama-70B without drafts and over a PCIe 6 x16 link per GPU that no
server offers (1.21 centrally, 1.09 with the network at the GPU's own collective efficiency; 1.14 / 1.06 at the review's inputs).
Even that cell needs a second switch layer inside the box, because the boxes need 56–72 switch ports and one 256-lane chip has 32: with
a traffic-aware tapered fabric it is 1.115 / 1.041, with whole-chip non-blocking switching 1.101 / 0.973 (fails), and with the tapered
fabric's leaf-uplink contention charged the network leg falls below 1 once the busiest uplink carries about 22 % more than average
(1.013 at 20 %, 0.983 at 25 %). So it is met only without drafts, with a tapered fabric, and with evenly loaded leaves. With drafts on both sides the
network leg falls to 0.62–0.65 (the central leg is 1.30–1.38, but only if short messages reach 70–80 % of line rate and two
half-batches overlap perfectly),
because every verified token adds its own query and output to each crossing while the B300 alone reads its KV once per step;
the LPDDR5X box never passes [model, `results/EXP72/`]. **In between on the old basis, refuted on the current one.**

**Packaging and space (E73).** Until E73 the only space rule was board area, under which the HBM designs "used" 0.3U. A box is now
sized by heat on provisioned power, package count per tray and board area, plus a host, calibrated to a DGX B300 class box (11U
modelled against 10U shipped), a liquid HGX B300 (4U) and a GB300 compute tray (1U body).

| | HBM3E 9-chip torus | HBM3E 8-chip mesh | HBM4 9-chip torus | GDDR7 via chiplets | CXL box (E71) |
|---|---|---|---|---|---|
| Height, liquid (air) | 4U (air only at the favourable corner, 9–11U) | 4U (same) | 4U (same) | 4U (same) | 8U (14U air) |
| Per four-year $ factor from packaging, mid | 0.95 | 0.95 | 0.96 | 0.95 | 0.96 |
| Tokens per 135 kW rack ÷ rack of ten 4U B300s | 0.37 | 0.38 | 0.37 | 0.32 | 0.10 |
| Tokens per rack ÷ GB300 NVL72 rack | 0.38 | 0.39 | 0.38 | 0.33 | 0.11 |
| Tokens per four-year $ ÷ NVL72 rack (rack cost included) | 0.84 | 0.85 | 0.72 | 0.69 | 0.43 |
| The same at the central references (Qwen3 ×1.33, Llama calibrated on Llama) | 0.97 | 0.99 | 0.84 | 0.80 | 0.50 |

[model + measured; `results/EXP73/stage1.json`, `stage2_nvl72.json`; four search workloads, drafts on both sides, B300 at its
GPU-favourable reference, NVL72 = 72 × the B300 per GPU × E41's GB300 ÷ B300 ratio (measured on R1, modelled elsewhere; Llama floored at 1.00;
450k tokens/s per rack); GPU-favourable rows on the monotone B300 reference (Decisions 16 Dec 00:05; `results/EXP73/round6_readings.json`);
the torus fits 9 boxes because ten would draw 135.7 kW, 0.5 % over the rack (ten would give about 0.41× a B300 rack’s tokens); DeepSeek-V3.2 at 128k scored without the busiest-group serving term, as everywhere else
(E73 basis fix, 15 Dec: the first E73 run charged it there and read 0.82 / 0.73 / 0.54 / 0.68 / 0.29 in the last row)]

Packaging moves the per-dollar scores by −4 to −5 % at central inputs (−12 to −16 % at the unfavourable corner). Against the
NVL72 rack the best designs are 0.84–0.85× per four-year dollar at the GPU-favourable references (HBM3E torus and full mesh, a
tie at model resolution) and 0.97–0.99× at the central ones; at the GPU-favourable references they reach 1.06–1.08× when the
NVL72's high price and power are stacked with the chassis's favourable packaging, and 1.00–1.02× with central packaging or the
NVL72's high price alone. Those last crossings are 0–2 % and rest on the 128k steady basis (about 0.97–0.99 if the busiest-group
excess is charged to the chassis alone at 128k), so by E73's rule the rack is "in between", on the line; with E70's replayed Qwen3
factors (applied to all four workloads) the torus is 0.77–0.86 at mid inputs on the GPU-favourable reference. The NVL72's own strength, one
large domain, does not transfer: wiring 2–4 boxes into one 18–36-chip torus loses 7–13 % per four-year dollar (a slice of a larger
torus loses its wrap-around links), and sharing one host per group is the E71 effect, not a domain gain (`stage2_groups.json`); with one host and enclosure shared by two
to four full-mesh trays the rack reaches 0.93–0.98× the NVL72 per four-year dollar (0.98 at four), a chassis-favourable bound below E71's floor of a
real PCIe root per box.

**Reading.** Neither direction changes the answer. Removing the host CPU from a box, or sharing one front end among several, is
worth about 7–10 % per dollar at mid inputs (E71), up to about 16 % when four trays also share one enclosure (E73 sensitivity),
and is the one transferable idea; the CXL near-memory box itself is too slow per dollar, and at real heights
the chassis leaders are 4U liquid boxes whose racks give about 0.4× a B300 or NVL72 rack's tokens.

## 6. What happened to the original hypothesis

The hypothesis had four parts. Each was tested.

1. **Aggregate commodity memory bandwidth over many inexpensive chips.** Bandwidth was never the binding problem. A 32-chip
   GDDR7 chassis had 61 TB/s against the B300's 64 [E41]. Converting bandwidth into tokens was the problem:
   - small chips split every attention group and expert exchange (1.53–1.83×);
   - 32 chips need a switched fabric whose parts cost $53k, while a cheap torus loses 0.58 → 0.45 with that many chips [E37];
   - compute sized to the roofline knee is too little for latent attention and for drafts.

   Among commodity memories GDDR7 always won. Its cost per GB/s at chip level is $0.61–1.11, against $3.8–13 for LPDDR5X and
   $16 for DDR5 RDIMMs (PHY, die edge, package and board included) [model, `tools/cost_per_bw_chip_level.py`]. Counting the memory
   alone at build cost, HBM3E and GDDR7 cost about the same per TB/s ($352 against $375, memory devices only) [model, E43]. HBM's advantage is that one compute chip can
   hold 7–8 stacks, several times GDDR7's bandwidth per chip. When HBM was added to the design space in E43, the scores rose.
2. **Latency does not matter at decode timescales.** For DRAM this is largely true: a step of 20–50 ms hides access latency. For
   NAND it fails, but on endurance and random read rate rather than latency:
   - Read disturb and endurance limit how much of a NAND tier can be read at every decode step. At 35 steps per second over a
     five-year life (the NAND study's horizon; four years would allow about a quarter more), only 2–36 % of an SLC tier's contents can be read per step (`docs/nand_lifetime.md`). Weights and live KV, which are read
     in full every step, cannot live there.
   - A NAND tier for DeepSeek-V3.2's sparsely read latent KV gives 0.42–0.63× of the DRAM-only chassis at 128k. Per-command read
     overhead, not array read time, limits a channel [model, E09].
3. **DDR5 RDIMMs and memory over CXL.** DDR5 lost to GDDR7 in every early comparison (E02–E04), so the searches dropped it. E23's
   fixed DDR5 reference (8 chips × 12 DDR5-6400 channels; 4.9 TB/s peak, 3 TB/s attained at the model's 0.62 DRAM efficiency; 120
   FP8 TFLOP/s per chip) scored only 0.02× the B300 per four-year dollar on DeepSeek-R1 and Qwen3 [model, E23]: at 35 tokens/s per
   user its bandwidth and compute allow only a very small batch. It is a reference for comparing attach methods, not a tuned DDR5
   design. Matching the B300's 64 TB/s of peak bandwidth with DDR5 RDIMMs would cost about $0.5M (16 GB RDIMMs, about $7.5 per GB/s) to
   $1M (32 GB RDIMMs at chip level, $16 per GB/s with PHY and board share) for the memory attach alone, one to two times the B300's
   whole four-year cost, before any compute, and more at the model's 0.62 efficiency [model, arithmetic]. MRDIMM was not modelled; LPDDR5X never led a search. E23 tested serial attach (CXL Gen5 and a Gen6 bound, and OMI) as the primary memory of a DDR5 chassis
   with 8 chips × 12 channels. It saves die edge (14.4 against 60 mm per chip). At equal capacity Gen6 gives 2.61 against 3.05
   TB/s per chassis and keeps 0.77–0.78× the direct-attach design's tokens per four-year dollar [model]. A second memory type per
   chip for the KV cache scored 0.31× the B300 per four-year dollar on the search workloads [E14]. No search traded the saved die
   edge for more CXL channels per chip, and CXL as a separate KV-capacity tier at long context was not tested.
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
(steady at 8k in, before speculation): 300 FLOP/byte gives R1 0.72 and Qwen3 0.93; 150 gives 0.57 and 1.41. Speculation favours the
higher setting.

Shipping accelerators use the same pattern of few large chips, each with several HBM stacks, on a direct-link torus. The stack
counts differ [vendor spec, E43 novelty check]:
- AWS Trainium2: 96 GiB HBM and 2.9 TB/s per chip, 2-D torus;
- Google Ironwood: 192 GB and 7.4 TB/s per chip, 3-D torus;
- Microsoft Maia 200: 216 GB HBM3E, direct links.

The one element not in shipping products is GDDR7 behind memory-interface chiplets. It needs:
- a chiplet edge of 1.6 mm per device, which is 1.9× the escape density AMD achieved on Navi 31;
- GDDR7 board reach beyond 32 devices per chip.

Both are estimates (Navi 31 is AMD's chiplet GPU, whose memory-interface chiplets are the precedent). The design loses on real
DeepSeek-R1 and Qwen3 traffic (0.55, and 0.60–0.90); it beats the B300 on Llama
against the calibrated reference (1.28–1.31) and on Qwen3 in the steady model from 32k tokens in (Section 8).

**With speculation in the objective (E69, E70).** The last search scored every design with draft tokens on both sides (evaluator
v5.8: tokens per four-year dollar over R1, Qwen3 and Llama at 8k in / 1k out and V3.2 at 128k, builder's margin 0.5). Plain grids
over about 60,000 designs agreed, and so did the OpenEvolve run, which stopped on a usage limit after 78 of 200 budgeted proposals
(36 distinct feasible designs), so the finding rests on the grids and holds inside the sourced envelope: speculation moves the lead from HBM4 (family best 1.02 without
drafts, 0.82 with, on the search's own reference) to HBM3E, 8 chips × 8 stacks of 24 GB on a full mesh or 9 chips on a torus, at 330 FLOP/byte (the most
compute per byte whose die still fits under unfavourable inputs) [model, `results/EXP69/refined.json`, `torus_330_check.json`].
Against the B300 these score:
- 0.91–0.93 with the Qwen3 and Llama B300 references at the GPU-favourable end (our model × R1's measured 1.546, on the
  monotone envelope: a B300 reference never falls as the speed per user drops; 0.93–0.95 without it);
- 0.95–0.97 with the Qwen3 reference at the Qwen family's own uplift (×1.33, E57);
- 1.07–1.09 with the Llama reference also at its own calibration (E52's central reference)
  [model, `results/EXP69/alt_refs.json`, `results/EXP74/readings.json`].

Each reference change multiplies every design's score by one constant (×1.039 and ×1.12), so the family order does not depend
on it. A win needs the GPU-favourable bound at 1 or above (Decisions, 12 Dec), so the reading is "in between". On replayed Qwen3
traffic (E70) the HBM3E designs keep most of their steady ratio but chat requests are short: at the GPU-favourable reference they
score 0.76–0.86 on chat and 0.94–1.08 on coding: the 9-chip torus (0.76–0.81 / 0.94–1.00) scores the same as the older HBM3E
per-chip design of Section 5.2 (0.77 / 0.95 at the R1 end; it replays on the same simulator table), the full mesh up to
0.86 / 1.08; with E73's 4U liquid packaging they lose a further 4–5 %.

## 8. Sensitivities

Each item states its basis.

**Memory price and seller's margin** (speculation basis) [model × sim, `results/PHASE7/spec_price.json`]:
- At HBM4's 2H26 price every Qwen3 HBM4 case clears the B300: 1.07–1.24 chat, 1.19–1.39 coding.
- At the 2027 price HBM4 breaks even with memory 8–39 % cheaper (chat) or within ±17 % (coding).
- For HBM4, a seller's margin of 0.27–0.47 (chat) or 0.42–0.56 (coding) also breaks even. The lower figure is the GPU-favourable
  end, and a claim that the chassis wins should hold even there. HBM3E needs 0.44 or below on coding and does not
  reach 1.0 on chat at the GPU-favourable end at any margin.
- HBM3E (today's price) breaks even on Qwen3 coding between 15 % cheaper and 35 % dearer memory.
- These move only the chassis's memory price. If the B300's price also fell with the HBM price (its 2.3 TB of HBM3E repriced
  at cost), the Qwen3 break-evens move by 0.01–0.15.
- The chassis's margin of 0.5 is a merchant chip seller's. NVIDIA's company gross margin, near 0.75 in its public filings, is
  the reference for a GPU [estimate].

**Context** (speculation basis) [model × sim]:
- In the steady model the chassis gains with context: at 32k tokens in every design is at or above the B300 on Qwen3 at both
  ends of the range at α 0.6 (HBM4 1.03–1.20, HBM3E 1.19–1.39, GDDR7 behind chiplets 1.01–1.18).
- On the replayed long-conversation trace the gain is small (HBM4 0.99–1.16), because most requests in a long-context trace are
  still short (median 7.4k).

**Per-user speed** (speculation basis, steady model, four workloads; E74, reviewed):
- The search's HBM3E designs (full mesh of 8 / 9-chip torus) against the B300 at the same per-user speed, at the GPU-favourable
  reference: 0.99 / 0.96 at 20 tokens/s, 0.93 / 0.91 at 35, 0.90 / 0.86 at 50, and 0.87–1.00 / 0.83–0.96 at 75 (central reading
  1.15 / 1.12, 1.09 / 1.07, 1.05 / 1.01, 1.02–1.14 / 0.97–1.08). Flat from 35 to 50 (−3.5 % / −5.4 %); at 75 the public B300 data do not decide, because
  DeepSeek-R1's measured B300 runs jump from 42.5 to 95.2 tokens/s per user, and the B300's measured ÷ model factor at 75 is either
  1.63 (straight line across the gap) or 1.42 (interpolated between the runs). Other measured frontiers inside that gap disagree: the B200's FP4 runs keep
  their factor up to 76 tokens/s, while the B300's and B200's FP8 runs lose about a quarter of it by 70–77 tokens/s (E74 addendum,
  exploratory). A dense-model witness (E76: public B200 Llama-3.3-70B runs, measured ÷ a Llama-calibrated model) keeps its
  factor from 35–50 to 70–75 tokens/s when read run by run (its preregistered frontier statistic, 0.90, shows no lean), so two
  witnesses lean each way and neither reading is preferred. No speed from 20 to 75 clearly exceeds parity at the
  GPU-favourable reference (best 1.00, the full mesh at 75 on the interpolated reading); the answer does not change [model, `results/EXP74/readings.json`].
- The reference here never falls as the speed drops (a B300 that serves faster users also serves slower ones; Decisions 15 Dec
  23:25, extended to every GPU-favourable number on 16 Dec 00:05). On that envelope the 35 tokens/s values are 0.91–0.93, against
  0.93–0.95 on the search's own rule (Section 7).
- From 35 to 75 the HBM4 torus gains (0.78 → 0.86–0.99; HBM4 seed 0.74 → 0.81–0.93) and GDDR7 via chiplets loses (0.71 → 0.57–0.66).
- Top per-user speed (model on both sides, drafts of up to three tokens, batch about 1): the chassis designs reach 5–20 % less than
  the B300 (B300 380 / 300 / 280 tokens/s per user on R1 / Qwen3 / Llama; HBM3E full mesh 350 / 270 / 260, 7–10 % less). The B300's fastest
  measured R1 run is 319 tokens/s per user, so these constants are unchecked at batch 1. Nothing binds at 20–75.
- Before speculation, HBM4 on Qwen3 coding was flat from 35 to 75 against the strongest simulated B300 (1.52 / 1.40 / 1.49) [E50].

**Whole request with prefill on GPUs** (speculation basis; E74, reviewed):
- R1 (carried over, multi-token prediction on both sides already): prefill costs 6.6–15.3× the decode machine; HBM3E 0.65 →
  0.93–0.97. Qwen3 coding with drafts: 1.1–3.1× (1.1–1.3 at 3.0 PFLOP/s).
- Adding the prefill GPUs both sides need pulls every ratio toward 1.0, because the decode machine becomes a smaller share of
  the bill; it cannot move a ratio across 1.0. With drafts the B300 decodes faster, so on Qwen3 prefill is a larger share than before:
  prefill ÷ decode GPU time per output token 2.8–3.3 (chat) and 2.7–3.1 (coding) at 1.3 PFLOP/s per GPU, against 1.5–1.7 without
  drafts (Llama 4.5–7.0 with drafts against 4.0–5.9; on Llama it falls at the central reading) [model, estimate, `results/EXP74/whole_request.json`].
- At the 3.0 PFLOP/s end (less prefill, so less dilution); "primary" here and below is the Qwen family's ×1.33 reference of
  Section 7: within 5 % of the B300 are Qwen3 chat at the primary reading (HBM3E
  full mesh 1.00, torus 0.98, HBM4 0.98) Llama at the GPU-favourable bound for HBM3E (0.98–1.00), and Qwen3 coding at the GPU-favourable reading (HBM designs
  0.97–1.02). The chassis stays more than
  5 % ahead on Qwen3 coding at the primary reading (full mesh 1.09, torus 1.06) and on Llama at its central reading (HBM3E 1.15–1.16),
  and more than 5 % behind on Qwen3 chat at the GPU-favourable reading (HBM designs 0.89–0.93), on Llama at the bound for HBM4
  (0.86–0.93), on DeepSeek-R1 (replayed HBM designs 0.92–0.93; about 0.94–0.95 estimated for the search's HBM3E designs) and for
  GDDR7 via chiplets everywhere except Llama central.
- The question asked was about the decode machine, so the verdicts above are decode-only. For a buyer of whole serving systems
  every difference is smaller.

**Newer GPUs**: against a modelled HGX Rubin NVL8 without speculation, the HBM4 chassis is 0.97 (0.64–1.31) on Qwen3 coding,
0.69 on chat and 0.36 on R1, against 1.52, 1.11 and 0.59 versus the B300 on the same basis: Rubin cuts the ratio by 36–39 %
[E48, model, estimate]. With drafts on both sides (acceptance 0.6; E48 addendum, reviewed) Rubin's token lead over the B300 falls
from about 2.9× to 2.1–2.5×: drafts amortise the B300's fixed per-layer and all-to-all time, while Rubin's KV fills its 250–288 GB
before it reaches the 35 tok/s limit (with unlimited capacity Rubin would gain more than the B300). HBM4 ÷ Rubin per four-year $ is
then 0.91–0.97 on Qwen3 coding and 0.73–0.83 on chat at the primary reference (0.78–0.83 and 0.62–0.71 with R1's uplift), against
1.08 and 0.97 versus the B300: a cut of about 10–25 % [E48, model, estimate, `results/EXP48/rubin_spec.json`].

Timing matters here. Any chassis designed now, HBM3E or HBM4, would ship in 2027–28 against Rubin, not the B300. With speculation
the Qwen3 range against Rubin is 0.67–0.83 on chat and 0.91–1.00 on coding (HBM4 and HBM3E per chip, Rubin HBM 250–288 GB, mid
price): behind on chat, short of even on coding.

## 9. What is not in the numbers

- **Design and software cost.** The chassis is priced as if its chips already existed. A new two-die accelerator needs:
  - chip design and masks at a leading-edge node, which public industry estimates put at several hundred million dollars
    [estimate];
  - a compiler and runtime;
  - serving software that reaches the central reading (Section 4.1).

  Together this is plausibly $300M to $1B [estimate]. Design cost and seller's margin are alternatives, not additions:
  - A merchant recovers design cost from the margin. At 0.5 the margin is about $52k per HBM3E chassis and $80k per HBM4 chassis
    (integrator markup included; two-thirds to four-fifths of it is the doubled HBM price), so a $300M design is recovered after about 4,000–6,000
    chassis, with nothing left for profit or operating cost. The GDDR7 chiplet design carries less margin ($41k; about 7,400 chassis).
  - A hyperscaler building for itself pays build cost plus design cost, and would likely also buy the B300 near its low price
    (×0.95 on the ratios). With $300M over 5,000 chassis ($60k each) its four-year
    cost is within −7 % to +4 % of the margin-0.5 case for the HBM designs, so their ratios stand (−4 % to +7 %, or about −9 % to +2 % with the B300 at its low price); the GDDR7
    chiplet design's falls about 7 %. With $1B ($200k each) they fall by 30–40 %; over
    50,000 chassis design cost is a few per cent [estimate, arithmetic].
- **Supply.** HBM and interposer capacity at contract prices for a new buyer; assembly yield with 7–8 stacks per package beyond
  the 0.83–0.85 modelled.
- **Reliability, serviceability and software maturity over four years.**
- **Residual value.** GPUs resell after four years; a custom chassis likely does not. Neither side is credited with resale.
- **Thermals.** 7–8 HBM stacks beside two logic dies are covered only by the perimeter and power rules.

## 10. Risks, ranked by how far each can move the answer

1. **The GPU's measured advantage over our model and whether chassis software can match it.** It decides DeepSeek-R1 (0.66 against
   1.02), spans ×1.166 on Qwen3, and decides Llama outright. Only measured B300 runs of Qwen3-235B and Llama-70B, and a chassis
   software stack, can close it.
2. **Draft acceptance on real traffic, and draft cost.** At α 0.5–0.7 the HBM cells span 0.74–1.38. Our draft model over-credits
   the one measured pair by 17–26 %, in an unknown direction for the ratio, by up to the width of the Qwen3 range.
3. **The chassis's selling price** (Section 2.3): about $10k–16k per accelerator is assumed, break-even prices are about $8k–18k,
   and merchant HBM accelerators sell for about $1,700–3,900 per TB/s against $1,100–1,250 assumed (E67): priced like a merchant
   (margin 0.6–0.75) the HBM3E ratios fall by 10–32 %.
4. **Design cost and volume** (Section 9). Covered by the margin above about 4,000–6,000 chassis; a $1B design at 5,000 chassis
   would cut every ratio by 30–40 %.
5. **Memory price year and seller's margin.** At a margin of 0.5, HBM4 at its 2H26 price clears the B300 on Qwen3. At its 2027
   price it needs a margin of at most 0.27 (chat) or 0.42 (coding) at the GPU-favourable end.
6. **Real-traffic factors.** They were measured without drafts (except E70's check on the search's HBM3E designs on Qwen3, 1–6 %),
   on layouts chosen at 8k tokens in, resolved to about ±2–3 %.
   Replay-rule changes have moved Qwen3 numbers by 5–10 %.
7. **GPU software age and precision.** January 2026 builds, and FP8 only on Qwen3 and Llama; both lean toward the chassis.
8. **Shared fixed per-layer time** (±20 %): without speculation the result held at 35 tokens/s per user and fell to even at 50; its effect
   on the speculation basis was not computed.
9. **Model class.** "About even" holds only for grouped-query mixture-of-experts models.
10. **Density and newer GPUs.** Per box, per kW and per rack the B300 and NVL72 lead; against Rubin the HBM4 chassis drops by
   36–39 % before speculation and about 10–25 % with drafts on both sides (Qwen3 coding 0.91–0.97).
11. **Memory efficiency** (Section 5.2): the chassis's HBM at 0.62 against the B300's fitted 0.76; equal values would be worth up to
   ×1.09–1.20 on HBM3E, enough to move Qwen3 coding from about even to ahead. Kept at 0.62 because 0.76 absorbs other model errors.
12. **Commodity-memory and fabric estimates** (chiplet edge, board reach, links). The links pass channel checks on the longest
   routes [E40]; none of these is decisive.

## 11. If one were built anyway

1. **For grouped-query mixture-of-experts models:** HBM per chip, about nine chips with 6–8 stacks each, two logic dies and a 2-D
   torus.
   - The replayed v5.7 designs, HBM3E (300 FLOP/byte, $148k) and HBM4 (150 FLOP/byte, $205k), are within 3–8 % of each other on every replayed trace at
     α 0.6 (unrounded values), and change order with acceptance, so neither is preferred.
   - HBM3E is the cheaper box at today's memory prices.
   - With speculation in the objective (E69) the search's HBM3E designs lead: 8 chips × 8 stacks on a full mesh or 9 chips on a
     torus, at 330 FLOP/byte (Section 7); they are the ones to build first, the full mesh's modelled lead not being seen in replay.
   - HBM4 depends on which year's HBM4 price applies. Its re-sized 9 × 6-stack variant does better across models than a 6 × 6
     design (R1 0.57; Llama 0.92–1.13 against the calibrated B300), but matches the B300 on Qwen3 only at the Qwen end (1.02–1.07).
2. **For dense models:** HBM3E per chip leads in every Llama reading (1.4–1.65 against the calibrated B300, 0.93–1.01 at the bound).
3. **For DeepSeek-R1-class models: none,** unless chassis software reaches the GPU's best. Kimi K2, also latent attention, was
   scored only in the steady model, unreplayed and without speculation, with a borrowed GPU factor (HBM4 1.04).
4. **Not recommended:** GDDR7 on the chip, GDDR7 behind chiplets, a NAND KV tier, serial CXL attach as primary memory, custom flat
   DRAM.

Any of these is a variant of a shipping accelerator. Building one would test a pricing and software argument, not a new
architecture, and only a buyer that can recover the design cost over large volume should consider it.

## 12. What would settle the open points

- **Measured B300 runs** of Qwen3-235B and Llama-3.1-70B at 35–50 tokens/s per user, with and without speculative decoding, in
  FP8 and FP4. These would replace the borrowed factors, narrow Qwen3, and decide Llama.
- **Draft acceptance** for Qwen3-235B measured on the replayed traces.
- **A public price for a merchant HBM4 accelerator** (or a better-sourced MI355X price), to test the HBM4 design's pricing.
- **Attention software maturity:** how close a non-NVIDIA accelerator's serving stack comes to TensorRT-LLM at large batch. This
  decides DeepSeek-R1.
- **A replay engine with pipelined layouts**, to settle the hand design [E36] and the 6-chip × 6-stack HBM4 variant [E62].
- **A complete speculation-aware OpenEvolve run**: E69's stopped at 78 of 200 proposals on a usage limit; its grids found the HBM3E
  designs of Section 7.
- **A measured B300 frontier between 45 and 95 tokens/s per user** (any model), to decide the 75 tokens/s reading (Section 8, E74).
  Per-user speed, the newer GPU and whole-request cost are now on the speculation basis (E48 addendum, E74).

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
| Drafts | Short for speculative decoding ("with drafts", "before drafts") |
| Hand design | The project's first chassis, designed by hand before the searches: 24 chips × 16 GDDR7 devices |
| Switch tray | The tray of Ethernet-style switch chips a many-chip chassis needs to join its chips |
| Navi 31 | AMD's RDNA 3 GPU, which puts its memory interfaces on separate chiplets beside the compute die |
| 64-lane torus | Each compute chip has 64 SerDes lanes wired directly to its neighbours in a 2-D ring-of-rings, with no switch |
| Pareto front | The designs not beaten on both of two scores at once |
| Niche | A cell of the search archive that keeps one design per kind, so the search keeps diverse designs |
| EAGLE-3; SPEED-Bench | A public draft-head method; a public benchmark of speculative decoding speed-ups |
| InferenceX | SemiAnalysis's public benchmark of GPU inference runs |
| NVIDIA AI Simulate | NVIDIA's open-source serving simulator built from measured per-operation GPU latencies |
| OpenEvolve | Open-source evolutionary search in which a language model proposes program edits |
| Shapley decomposition | Splits a ratio into terms by averaging each term's effect over all orders of adding them |
| 2H26 | Second half of 2026 |

## Appendix B. Experiments cited

| Code | What it did |
|---|---|
| E01 | Calibrated the step model on public GPU runs |
| E02, E04 | First chassis-against-B300 comparisons (DDR5, LPDDR5X, GDDR7, custom memory); inputs v3 inside the technology envelope |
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
| E67 | Public prices of merchant HBM accelerators against the chassis's assumed selling price |
| E68 | Term-by-term split of where the final HBM designs lose tokens per TB/s against the B300 |
| E69 | Design search with speculative decoding in its objective (grids and OpenEvolve), and its winners at the central references |
| E70 | Replayed Qwen3 traffic factor of the HBM3E designs, re-based |
| E71 | CPU-less CXL near-memory chassis |
| E72 | The CXL box as a KV and attention tier beside a B300 |
| E73 | Packaging and space: box heights, racks at fixed power against B300 and GB300 NVL72 racks, multi-tray groups |
| E74 | Per-user speed (20–75 tokens/s, top speed) and whole-request cost with prefill on GPUs, on the speculation basis |
| E75 | Decode on commodity DDR5 (llama.cpp on a two-socket EPYC server): attained ÷ spec bandwidth against batch |
| E76 | A dense-model (Llama, public B200 runs) witness for the B300's measured ÷ model factor at 75 tokens/s |

## Appendix C. Files

- Synthesis: `experiments/PHASE7_synthesis.md`, latest sections from "After EXP53".
- Winners: `docs/S4_explain_winners.md`.
- Experiment notes: `experiments/EXPnn_*.md`. Results: `results/EXPnn/`, `results/PHASE7/`.
- Evaluator: `search/evaluator.py` (v5.7; v5.8 adds the speculation objective, E69). Final designs: `search/seeds/v57/`; the GDDR7 chiplet variant is program 2ab1238e in
  E44.
- Prices: vault `assets/prices.csv`.
- Rulings, plan, log, registry: vault folder `20_Research/Decode_Chassis/`.
- Deck: https://claude.ai/artifact/GW1Hjvk5RQJesNuvdqcetg.
