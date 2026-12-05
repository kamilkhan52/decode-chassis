# Search device level v2: which new memory organisations enter the design language (2026-12-05, session 7)

The plan's device level v2 named three additions after the custom DRAM die of v1: a NAND tier, gain cells, and near-bank
(processing-in-memory) compute. Each was screened against the workload set before spending search budget on it.

## 1. NAND tier: out (EXP09, preregistered model experiment)
Dense decode reads every resident byte every step, which the NAND lifetime rule forbids (docs/nand_lifetime.md). The one
sparse-read workload, DeepSeek-V3.2's latent KV at 64k–128k, was modelled in full (model/nand_tier.py): the best tier reaches
0.42–0.63× the tokens per four-year dollar of the best DRAM-only chassis for every reuse length, and at most 0.99× with every
flash input favourable. The binding limit is the rate of small random reads (about 125k scattered 576-byte reads per
sequence per step). Parked agent sessions remain untested (Plan 2.6; needs a serving-level model).

## 2. Near-bank compute: out (screen, `[model]` attention FLOPs from model/gpu_step.py, PIM bounds from data/tech_envelope.yaml)
Shipped near-bank compute is sized at 1–2 FLOP per byte of bank-internal bandwidth (pim_flops_per_internal_byte: HBM-PIM,
GDDR6-AiM, LPDDR5-PIM; 2.0 is a proposal) `[vendor spec]`. Decode attention needs far more per KV byte read (FP8 KV, from
attn_decode_flops ÷ KV bytes):

| Workload | Attention | FLOP per KV byte |
|---|---|---|
| Llama-3.3-70B, gpt-oss-120b | grouped-query, 8 query heads per KV head | 16 |
| Qwen3-235B, Qwen3.5-397B | grouped-query, 16 per KV head | 32–34 |
| DeepSeek-V3.2 at 128k | MLA + sparse index | 147 |
| Kimi K2, DeepSeek-R1 at 8k | MLA (all heads share one latent) | 242–484 |

So near-bank units can consume internal bandwidth at only 1/8 (best case) to 1/480 of the rate attention needs. With
bank-internal bandwidth about 8× the pins (GDDR6-AiM: 16 banks × 32 B × 1 GHz = 512 GB/s against 64 GB/s) `[vendor spec]`,
the best case (Llama, 2 FLOP/B) delivers about 1× the external bandwidth, while the PIM die gives up 20–27 % of its area and,
in the only like-for-like case, half its capacity (pim_area_overhead_fraction, pim_die_capacity_ratio_vs_standard). Raising
the FLOP-per-byte ratio costs area roughly in proportion (envelope note), so a 16 FLOP/B bank unit would cost several times
the array. Weight GEMV at decode batch sizes of hundreds is worse still. Near-bank compute fits batch-1 GEMV, not batched
decode of modern attention. Revisit if a model with multi-head (group size 1) attention at long context enters the set.

## 3. Gain cells, eDRAM, monolithic 3D DRAM: out (screen, envelope entries)
- eDRAM arrays are 0.0175–0.029 Gb/mm² (edram_array_density), 15–25× less dense than DDR5-class DRAM (0.43): an 800 mm² die
  holds under 3 GB. Decode needs hundreds of GB per chassis (useful capacity ≈ bandwidth × time per token).
- IGZO 2T0C gain cells: retention 100–1,000 s is attractive, but no Gb-scale array density has been demonstrated
  (igzo_2t0c_gain_cell_retention_s note), so the envelope can only price them with a penalty on 3D-DRAM density.
- Monolithic 3D DRAM: the best functional part has 5 tiers and is less dense than planar DRAM; about 75 tiers are needed to
  match it (dram_3d_stacked_cell_layers).
None of these changes what limits a decode chip's memory, which is bandwidth per unit of die edge and cost per bit; a custom
DRAM die's bandwidth is set by activation limits (tFAW) and its interface, not its cell type.

## Consequence for the search
S2 runs on the v2 evaluator with the commodity memories plus the v1 custom DRAM die. To fight the diversity collapse seen in
EXP05, the next widening should be at *system* level (a chip with two memory types, for example weights on GDDR7 and KV on
LPDDR5X: the "attention-tier hybrid" seed the S1 design named), not device level.
