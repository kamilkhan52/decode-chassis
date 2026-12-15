# EXP48: does the Qwen3 result survive against the HBM4 generation's GPU (HGX Rubin NVL8)?

Preregistered 2026-12-11 23:53 PT (Claude Opus 5.5, research session), before any EXP48 number.

## Question
The EXP45 review (finding 4) noted that an HBM4 chassis at 2027 HBM4 prices is contemporary with NVIDIA Rubin, not the B300.
Kamil fixed the B300 as the main baseline; this is a sensitivity that decides how the Qwen3 result may be worded. Does the
HBM4-per-chip chassis still beat an 8-GPU HGX Rubin server per four-year dollar on Qwen3-235B traffic?

## Inputs (public; every Rubin value a band) [vendor spec, estimate]
- Per GPU: HBM4 bandwidth 16.25 / 19.2 / 22 TB/s (HGX Rubin NVL8 revised page 130 TB/s ÷ 8; reported revised per-GPU 19.2;
  original 22) — https://www.nvidia.com/en-us/data-center/hgx/ (system page), https://wccftech.com/nvidia-quietly-lowers-vera-rubin-hbm4-bandwidth-by-up-to-26-nvlink-speeds-also-reduced/ ,
  https://www.techpowerup.com/350947/nvidia-shares-rubin-gpu-deep-dive-and-die-annotation . Capacity 250 GB usable (2 TB
  system revised; B300 uses 268 of 288). NVFP4 50 PF sparse → 25 PF dense (NVIDIA footnote: dense = ½ sparse); FP8 12.5 PF
  dense [estimate: ½ FP4, as Blackwell]; NVLink 6 3.6 TB/s bidirectional → 1.8 TB/s per direction.
- HGX Rubin NVL8 price: no public price (sold on quote). Scaled from analysts' rack estimates against the project's GB300 NVL72
  band ($3.7 / 4.0 / 4.97M): Vera Rubin NVL72 $5–6M (Wolfe), $7.8M (Morgan Stanley, May 2026), $9.1M (Bernstein, June 2026)
  (secondary: https://enzu.com/nvidia-vera-rubin.php , https://flexicloud.co/blogs/nvidia-vera-rubin-explained) → HGX
  Rubin = HGX B300 $425k × 1.375 / 1.95 / 2.28 = $584k / $829k / $969k [estimate]. Low price is GPU-favourable.
- System power 18 / 20 / 24 kW (B300 HGX 14 kW; Rubin GPUs ~1.8–2.3 kW each) [estimate].
- Software: the B300's measured ÷ model factor (1.546) is applied to Rubin too (same TensorRT-LLM stack; GPU-favourable).

## Method (`tools/exp48_rubin.py`)
Add `rubin` to `model/gpu_step.py` HW (mid values; the script varies them). Rubin ÷ B300 tokens per server from the step model
at 35 tok/s per user, Qwen3-235B FP8, at 8k / 1k and at the 24k windows' mean lengths (2,151 / 416 chat, 5,836 / 796 coding);
the 1.546 factor cancels. Four-year cost = price + kW × $6,297. Chassis ÷ Rubin = the applied chassis ÷ B300 number (EXP47,
traffic factor assumed equal for both GPUs) × (B300 tokens per four-year $ ÷ Rubin's). Also DeepSeek-R1 for completeness.

## Decision rule
Primary: HBM4 chassis on Qwen3 coding traffic at mid bandwidth (19.2 TB/s), mid price and mid power.
- ≥ 1.0× Rubin → the Qwen3 result survives the generation change; < 0.9× → it does not (the deck then says "beats the
  B300 but not its HBM4-generation successor"); between → "about even with Rubin". The full band is reported either way.

## Result (2026-12-11 23:54 PT)
Step model, Qwen3-235B FP8 at 35 tok/s per user, mid Rubin inputs: **Rubin ÷ B300 tokens per 8-GPU server 2.97 at 8k / 1k, 2.97
on chat lengths, 2.91 on coding; R1 3.0–3.1** (bandwidth ×2.4; the fixed per-step time is spread over a larger batch, so tokens
grow faster than bandwidth) [model, `results/EXP48/rubin.json`, `tools/exp48_rubin.py`]. Four-year cost $955k mid (B300 $513k).

| Chassis ÷ HGX Rubin NVL8 per four-year $ (EXP47-applied traffic numbers; Rubin's traffic factor = B300's) | mid | band (bandwidth × FP8 × price × power) |
|---|---|---|
| HBM4 per chip, Qwen3 coding | **0.97** | 0.64–1.31 |
| HBM4 per chip, Qwen3 chat | 0.69 | 0.44–0.93 |
| HBM4 per chip, DeepSeek-R1 | 0.36 | 0.20–0.43 |
| HBM3E per chip, Qwen3 coding / chat | 0.69 / 0.59 | 0.45–0.93 / 0.38–0.79 |
| GDDR7 via chiplets, Qwen3 coding / chat | 0.52 / 0.46 | 0.34–0.70 / 0.30–0.62 |

**Decision rule: 0.97 at mid → "about even with Rubin" on Qwen3 coding traffic; below it on chat (0.69) and far below on
R1.** The Qwen3 result holds against the B300 only: against its HBM4-generation successor the chassis is at best even, and
only at a high Rubin price. Caveats: Rubin is modelled (no measurement), with the B300's software uplift and B300-fitted
overheads; its price is scaled from analyst rack estimates; the chassis keeps HBM4 at 8 Gb/s per pin while Rubin runs ~11
(at 10.7 Gb/s the HBM4 package would draw 1,770 W against the 1,400 W per-package cap, so a faster-pin chassis needs a
re-sized design; not searched).

## Addendum, preregistered 2026-12-15 04:20 PT: Qwen3 against Rubin with speculation on both sides (deck request)
**Question.** EXP48 compared the chassis with HGX Rubin NVL8 on Qwen3 without drafts (R1 always had its multi-token head on
both sides). With EAGLE-style drafts on both sides (acceptance 0.6, as EXP53/EXP57), does the HBM4 chassis still sit near
Rubin on Qwen3 coding per four-year $, and does the "Rubin cuts it" reading on the deck change?
**Method** (`tools/exp48_rubin_spec.py`, model only): Rubin ÷ B300 tokens at 35 tok/s per user from the same step model with
drafts (depth 0–3, best wins; the no-draft layout also allowed, max of the two, as `exp69_refs.py`), Qwen3 FP8 at the chat and
coding window lengths, over EXP48's Rubin bands (bandwidth, FP8, price, power). Chassis ÷ Rubin = EXP57's chassis ÷ B300 with
drafts (primary ×1.33 and the R1-uplift bound) × B300 four-year cost ÷ Rubin's ÷ (Rubin ÷ B300 tokens).
**Reading rule.** Report the mid value and band. If HBM4 coding at the primary reference stays ≥ 0.9 at mid, the deck's
"Rubin cuts it" stays a cut, not a refutation; if it falls below 0.75 at mid, Rubin refutes the Qwen3 coding parity. Prior: the
drafts add compute per byte read, and Rubin has more FP8 per byte than the B300 (about 650 vs 560 FLOP/byte), so Rubin gains
a little (a few %).

### Result (2026-12-15 04:18 PT, before review) [model, `results/EXP48/rubin_spec.json`, `tools/exp48_rubin_spec.py`]
Rubin ÷ B300 tokens per server at mid Rubin inputs, Qwen3 FP8, 35 tok/s per user: **2.17 chat / 2.08 coding with drafts on both
sides**, against 2.97 / 2.91 without (EXP48). The B300 gains 1.90× (chat) and 2.12× (coding) from drafts (layouts tp2 ep2 d=3,
tp4 ep4 d=2); Rubin gains 1.39× and 1.51× (same layouts). **The prior was wrong in direction:** Rubin gains less, not more.

| chassis ÷ HGX Rubin, per four-year $ (mid; band over Rubin bandwidth, FP8, price, power) | chat | coding |
|---|---|---|
| HBM4 9 × 7, B300 reference ×1.33 (primary) | 0.83 (0.54–1.03) | **0.97** (0.66–1.22) |
| HBM4 9 × 7, R1-uplift bound | 0.71 (0.47–0.88) | 0.83 (0.56–1.04) |
| HBM3E per chip, primary | 0.77 (0.50–0.95) | 0.99 (0.68–1.25) |
| GDDR7 via chiplets, primary | 0.60 (0.39–0.74) | 0.77 (0.52–0.97) |
EXP48 without drafts: HBM4 0.69 chat / 0.97 coding. Rubin's cut relative to the B300 shrinks from 36–39 % to about 10–15 %
(HBM4 coding 1.08 → 0.97, chat 0.97 → 0.83, primary), because the B300 already gains more from drafts than Rubin does; the chassis's
standing against Rubin on coding is unchanged (0.97) and better on chat. **Reading by the rule: HBM4 coding at the primary
reference stays ≥ 0.9 at mid, so Rubin is a cut, not a refutation.** Status: awaiting a fresh Opus review of why Rubin's draft gain
is smaller (`results/EXP48/review_spec_2026-12-15.md`); not on the deck until it stands.

### After the fresh review (2026-12-15 04:23 PT; `results/EXP48/review_spec_2026-12-15.md`, "stands with changes", applied)
**Cause (replaces my prior's FLOP-per-byte reasoning):** with drafts Rubin becomes **capacity-bound**: its 250 GB fills with KV
(batch 837 chat / 1,004 coding) at a 17–18 ms step, about 57 tok/s per user, leaving ~40 % of the time budget unused, while the
B300 stays speed-bound (its 10.5 ms of fixed per-layer and all-to-all overhead is what drafts amortise; that floor is also why
Rubin ÷ B300 without drafts, 2.97, exceeds the 2.4 bandwidth ratio). With unlimited capacity on both, Rubin gains more (2.43–2.76×
against 1.90–2.15×), as the prior said. Layout search, the Rubin HW entry, the MTP toggling and the EXP57 draft basis were checked
and are correct (B300 with drafts 91,083 / 54,461 tok/s = EXP57's).
**Change applied:** Rubin usable HBM is now a band (250 / 268 / 288 GB) in `tools/exp48_rubin_spec.py` (reproduces the reviewer):

| Rubin HBM (mid bandwidth, price, power) | Rubin ÷ B300 chat / coding | HBM4 ÷ Rubin primary | R1-uplift bound |
|---|---|---|---|
| 250 GB | 2.17 / 2.08 | 0.83 / 0.97 | 0.71 / 0.83 |
| 268 GB | 2.34 / 2.15 | 0.77 / 0.93 | 0.66 / 0.80 |
| 288 GB | 2.47 / 2.21 | 0.73 / 0.91 | 0.62 / 0.78 |

Full band (162 combinations): HBM4 primary chat 0.48–1.03, coding 0.61–1.22. KV is sized at the maximum context for every
sequence (project-wide practice; at the mean context Rubin ÷ B300 is 2.26 / 2.10, chassis ÷ Rubin 0.79 / 0.96).
**Corrected reading:** drafts narrow Rubin's token lead over the B300 from about 2.9× to 2.1–2.5×, because Rubin's HBM fills
before its per-user speed limit. HBM4 chassis ÷ Rubin per four-year $ (primary reference, mid inputs) **0.73–0.83 chat,
0.91–0.97 coding**; against the B300 it was 0.97 / 1.08, so Rubin cuts the chassis's standing by about 10–25 % with speculation on
both sides (36–39 % without). By the rule (coding ≥ 0.9 at mid) Rubin is a cut, not a refutation, narrowly.
