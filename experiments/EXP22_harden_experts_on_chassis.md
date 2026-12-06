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

**Decision, 2026-12-06. Keep whole decode as the only search role in G4 and G5.** All four workloads
fell below parity when batch overlap was removed, so EXP22 triggered the preregistered refutation
rule for an experts-only search role. Raising the standalone B300 reference also erased the central
gain across the four workloads. The result applies to this two-batch schedule, hardware envelope and
per-user speed target.

### One stress at a time

Ratios are tokens per four-year dollar for B300 plus expert chassis divided by B300 alone at
35 output tokens/s per user. Each cell allows a different chassis from the preregistered grid.
[model] Unrounded values in `results/EXP22/cases/`, raw output at `c05940a`, replay and diagnostics
in `results/EXP22/audit.json` at `3cef821`.

| Setting | R1 8k | V3.2 32k | V3.2 128k | Qwen3-235B 8k |
|---|---:|---:|---:|---:|
| Earlier central control | 1.245 | 1.273 | 1.095 | 1.458 |
| Corrected central | 1.230 | 1.212 | 1.067 | 1.458 |
| Serial batches | **0.843** | **0.891** | **0.879** | **0.977** |
| 53 µs fixed time per chassis layer | 1.198 | 1.161 | 1.023 | 1.373 |
| 20 µs per crossing | 1.198 | 1.173 | 1.044 | 1.405 |
| High network link price | 1.175 | 1.162 | 1.022 | 1.395 |
| Half expert matrix-multiply efficiency | 1.216 | 1.188 | 1.058 | 1.437 |
| Faster B300 attention on both sides | 1.450 | 1.264 | 1.086 | 1.458 |
| Network at fitted B300 collective efficiency | 1.154 | 0.932 | 1.020 | 1.373 |
| Routing shifts between balancing updates | 1.216 | 1.189 | 1.067 | 1.439 |
| High chassis inputs, low B300 price | 1.074 | 1.005 | 0.893 | 1.209 |
| Unbalanced placement, central or pessimistic | 1.233 | 1.218 | 1.058 | 1.437 |
| Combined adversarial timing and routing | 0.659 | 0.720 | 0.731 | 0.574 |

Serial timing is the lowest preregistered single result for each workload. In the central case one
GDDR7 chassis costs $66–102k before network links and the pair draws 19.2–22.6 kW provisioned,
against 14 kW for B300 alone [model and estimate, central case files]. This is an additive serving
comparison and the pair exceeds the standalone server's power budget. The combined setting stacks
serial timing, per-layer and crossing costs, link price, reduced chassis compute efficiency, faster
B300 attention on both sides and routing drift. It keeps mid build prices and the central network
bandwidth efficiency. The all-high chassis build input stress changes power and physical inputs
together with prices, so its result measures the bundled downside.

### What overlap and chassis sizing buy

Two smaller batches can interleave GPU attention for one batch with expert execution for the other.
The timing model uses the slower of the two stages as the cost of each overlapped half-batch.
That removes wait time from the modeled critical path. The serial case pays both stages in sequence.
The model aggregates per-layer times and does not simulate pipeline fill, uneven layers, or the
sequencing of draft work. Its central result credits all the ideal saving.

Crediting only **half** the saving gives 0.959 / 1.011 / 0.941 / 1.135×, in table order. At
**75%** it gives 1.056 / 1.093 / 0.996 / 1.266×, and at **90%** it gives 1.140 / 1.148 / 1.034 /
1.364× [model, case files `p_overlap_*`]. These are exploratory interpolations. Only Qwen3 stays
above the admission threshold at half the modeled saving, and it still fails the serial stress.

Allowing a different chassis in each cell absorbs much of the compute penalty. Holding each
central chassis fixed, serial timing gives 0.647–0.808× and halving the expert efficiency gives
0.784–1.057×. The latter compares with 1.058–1.437× when the chassis can change. With pessimistic
static routing the fixed boxes give 0.696–0.911×, even though the separately sized boxes recover to
1.058–1.437× by provisioning compute headroom and avoiding replica reads [model, `audit.json`].
The Qwen3 routing inputs are estimates from prefill and related-model data. The skew model only
multiplies the expert compute term, so it cannot capture effects on dispatch, memory locality, or
tail latency. The result narrows the original prior in the re-sized cases. Serial timing dominates,
while compute efficiency and routing skew matter when the hardware is fixed.

### Stronger B300 comparison and production anchor

The main stress table preserves EXP21's fitted baseline to isolate changes. With the split timing
unchanged, using the stronger standalone B300 gives **0.796 / 0.784 / 0.690 / 0.943×** centrally
at 35 tok/s per user. For R1, the split produces 45.44k tok/s at $647k over four years. The measured
B300 frontier is 45.28k tok/s at $513k over four years. The other three denominators are
GPU-favourable model estimates. The V3.2 32k figure applies the same R1 uplift as the standing reference
because the frozen reference cache lacks a 32k row. The s6 result can improve the split's ratio
because its attention gets faster on the split side too [model and measured frontier, `audit.json`,
`results/S1/gpu_ref_v2.json`].

MegaScale-Infer shows that a GPU attention tier and separate expert tier can work in production.
Its paper reports up to 1.90× decode throughput per GPU in its homogeneous evaluation and a
heterogeneous H20/L40S result up to 1.86× per cost against TensorRT-LLM. The authors use a 150 ms
between-token target and a multi-batch pipeline. EXP22 targets about 28.6 ms, with different
hardware and model weights. The production result supports the mechanism and leaves the tighter
latency claim uncalibrated [paper, evaluation and production sections, extracted in literature note
B §9]. [MegaScale-Infer](https://arxiv.org/html/2504.02263).

### Reproduction

`python3 -B -W error::RuntimeWarning tools/audit_exp22.py` checks all 76 saved files, reproduces
the four original central controls, and replays the reported 35 tok/s winners under each hardened
setting before scoring the fixed boxes. During the audit, partial overlap initially produced an
invalid subtraction when both timings exceeded HBM capacity. Masking that subtraction removes
the warning, and replay reproduces the archived feasible winners to numerical precision
[measured, `3cef821`]. The full suite passes 168 tests [measured, pytest]. No GPU time was used.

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
