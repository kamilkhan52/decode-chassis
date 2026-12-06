# EXP22: harden the experts-on-chassis split (Plan G1b)

Preregistered 2026-12-06 (Claude research session) before any EXP22 case was computed. Code: `model/split_decode.py`
(new knobs, defaults reproduce EXP21) and `tools/run_exp22.py`. Inputs are frozen as in EXP21 (`c855cf9`: EXP01/EXP03
GPU fit, chassis inputs v3, `data/workloads.yaml`); the routing-skew inputs come from the literature note
`docs/lit/J_moe_expert_load_imbalance.md` and are copied into `results/EXP22/imbalance_inputs.json` before the run.
The only results seen before writing this note are EXP21's (`results/EXP21/reverse_summary.json`).

## Question

EXP21 found that putting one HGX B300's routed experts on a small GDDR7 chassis (B300 keeps attention, KV and the
non-expert weights, at tensor-parallel width 1) gives 1.09–1.46× tokens per four-year dollar at 35 tok/s per user on
the four MoE workloads, but 0.64–0.81× when four adversarial changes are applied together. **Which single factor
breaks it, and does it survive EXP21's known optimisms once they are corrected?** The answer decides whether
`role = experts only` enters the search's design language (Plan G4).

## Method

**New corrections (applied to every EXP22 setting except the EXP21 reproduction, `central21`).** Together they define
`central22`:
1. *MTP draft layer.* DeepSeek's draft module is one more MoE layer with all 256 routed experts. In EXP21 its expert
   time stayed on the GPU but its weights were not charged to HBM. Now they are (6.3 GB at NVFP4 per GPU at tp1).
2. *Routing skew with rebalancing.* Production decode deployments replicate hot experts (DeepSeek's EPLB). The chassis
   holds 1/8 extra expert copies (more capacity, and every copy is read each step), and the busiest chip's expert
   FLOPs are multiplied by the busiest-to-mean load factor measured after rebalancing: 1.12 at 16 chips and 1.2 at 32,
   interpolated linearly in log(chip count) and floored at 1 (`model/split_decode.imbalance_at`). Only the compute term
   is multiplied: a chip streams all its experts' weights every step whatever the routing, so a chip with spare compute
   absorbs skew. Values from `docs/lit/J_moe_expert_load_imbalance.md` §2 [estimate, anchored on TensorRT-LLM, vLLM and
   SGLang measurements, paper], frozen in `results/EXP22/imbalance_inputs.json`.

B300 alone gets no extra imbalance term: its fitted efficiencies come from measured throughput with real routing, so
they already contain its own imbalance at 8-way expert parallelism. Charging the chassis alone is the conservative
reading.

**Single-factor stresses, each applied alone on top of `central22`:**

| Name | Change | Source of the value |
|---|---|---|
| s1_no_pingpong | serial timing only (no two-micro-batch overlap) | EXP21 adversarial |
| s2_layer_53us | 53 µs fixed time per MoE layer on the chassis (was 15) | the whole reference per-layer overhead, EXP01 |
| s3_cross_20us | 20 µs per network crossing (was 10) | EXP21 adversarial |
| s4_link_high | $8,268 per 800G link (was $4,501) | EXP21 high price |
| s5_gemm_half | chassis expert-GEMM efficiency halved (0.227 instead of B300's fitted 0.455) | EXP21 adversarial |
| s6_b300_frontier | B300's attention efficiency raised until its DeepSeek-R1 throughput matches the measured frontier, on both sides | EXP21 adversarial (`results/EXP21/adversarial_eta.json`) |
| s7_net_eq | network at B300's own fitted collective efficiency (0.176 of NIC bandwidth, was 0.8) | EXP21 post hoc check |
| s8_skew_drift | rebalanced, but traffic drifts between refreshes: 1.5 at 16 chips, 1.8 at 32 | note J (vExpert 1.75 at 32 devices; RankCast) |
| s9_prices | chassis priced at the high value of every v3 input; B300 at its low price ($400k) | `data/chassis_inputs_v3.yaml`, EXP21 |

Also reported, outside the decision rule: no rebalancing at all (`d_static_central`: DeepSeek 1.8 / 2.2 and Qwen3
2.0 / 2.6 at 16 / 32 chips; `d_static_pess`: 2.3 / 2.9 and 2.5 / 3.5, no replicas); `adv22`, all of EXP21's adversarial
changes plus s8 and the corrections; and `central22` at 20 and 50 tok/s. Static placement is descriptive only because
every published wide-EP decode deployment rebalances, and replicas are cheap on a capacity-rich chassis. (This
choice was made after reading note J and before any run; the first draft of this note had a static pessimistic s8.) Everything else is as EXP21: the best of the Pareto-pruned v3 designs (rebuilt at high prices for s9)
and N ∈ {1, 2, 3, 4, 6, 8, 12, 16} chassis, serial or ping-pong timing, the best MTP depth and GPU width.

**Production anchor.** MegaScale-Infer (ByteDance, arXiv 2504.02263) runs the same split in production with experts on
L40S and attention on H20, reporting up to 1.86× per-cost decode throughput against TensorRT-LLM and a 1.5–2.0× serving
cost cut on about 10,000 GPUs, at a 150 ms time-between-tokens target [paper]. A modeled gain well above that, at a
tighter per-user speed and against a stronger baseline, would be a warning sign. We compare our central and stressed
ratios with it qualitatively. It is not a calibration point (different hardware, model, SLO and baseline).

## What would support or refute

At 35 tok/s per user, per four-year dollar, per workload (DeepSeek-R1 8k, V3.2 32k, V3.2 128k, Qwen3-235B 8k):
- **Role enters the design language (G4):** for at least one workload, `central22` ≥ 1.10× and every single stress
  s1–s9 keeps it ≥ 1.10×. The role is then searched, and the workloads that fail are named with their binding stress.
- **Held-out variant only:** no workload passes the rule above, but at least one keeps every single stress ≥ 1.00×.
- **Refuted as a role:** every workload has at least one single stress below 1.00×.
The prior (stated before running): s5 (GEMM efficiency) and s8 (skew drift) bind hardest, because EXP21's best chassis is
compute-bound at 60–120 FLOP/B; s1 (ping-pong off) is next; the network stresses cost little because the expert
split moves ~18 KB per token per layer.

## Result

(to be filled after the run)

## Closeout checks added after the preregistered run

The previous session saved the preregistered cases and an exploratory partial-overlap run before its quota stopped it.
The latter credits 50%, 75%, or 90% of the modeled two-batch schedule's saving over serial timing (with serial available
as a fallback). It is a sensitivity interpolation, with no measured overlap efficiency.

Before computing the closeout checks, freeze each workload to its saved central chassis, vary the existing timing and
price settings, and let the runtime choose batch, GPU layout and draft depth. This tests whether changing the box hid
the individual stresses. Independently verify the saved case set, ratio arithmetic and speed limits, and compare the
unchanged split throughput against the stronger of the case's B300 and the standing project reference. Use the existing
measured InferenceX reference for R1 and the GPU-favourable proxy on the other three workloads. This denominator-only
check leaves split-side timing unchanged. It differs from s6, which changes the attention speed on both sides. It adds
no new design search and does not change the preregistered decision rule.
