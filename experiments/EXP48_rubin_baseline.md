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
