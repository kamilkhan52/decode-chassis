# EXP02 review 1: adversarial check of the chassis vs HGX B300 result

Reviewer: independent agent (Claude Opus 5.5), 2026-12-04. Scope: experiments/EXP02, EXP01, docs/anchor_rtx_pro_6000.md,
model/{gpu_step,gpu_baseline,chassis}.py, data/chassis_inputs.yaml, tools/run_exp02.py, tools/exp02_analyze.py,
results/EXP02. Reference point is DeepSeek-R1 FP4 at 35 tok/s per user, base setting. The chassis there is 48 chips,
each with 16 GDDR7 devices of 2 GB, 250 FLOP/B and 8 lanes, priced at $160k. Its ratio is 1.08 and its throughput
ratio is 0.35. Scratch scripts are in /tmp/rev1/ and no repo file was changed. "Ratio" means chassis tok/s per $
divided by GPU tok/s per $.

## Ranked findings (largest effect on the DeepSeek 35 tok/s ratio first)

**1. The overhead and efficiency assumptions decide the answer, and the design case takes the favourable side of
each.** The design case assumes 20 µs per layer, which is 2.65× better than NVIDIA's mature stack (53 µs, fitted). No
evidence is given for it. It also assumes HBM-fitted memory efficiency η_mem = 0.76 on GDDR7, although the only
GDDR7 measurement (RTX PRO 6000) gives 0.49. Finally, it assumes an Ethernet fabric matches NVLink collective latency.
Re-runs with the full design search (`/tmp/rev1/sens.py`, DeepSeek 35):

| Setting | Ratio |
|---|---|
| Design case | 1.08 |
| η_mem 0.62 only | 0.90 |
| GPU-equal per-layer overhead (53 µs) | 0.90 |
| Collective latency 2× | 0.53 |
| η_mem 0.49 only | 0.61 |
| 53 µs, 1.5× collectives, η_mem 0.62 together | **0.40** (throughput 0.10×) |

The chassis runs about 6 sequences per chip. Fixed costs are 8.8 ms of its 28.6 ms step, and 5.9 ms of that is 116
expert all-to-alls at 50 µs each, so the result sits on the steep part of the throughput curve. On the other side, I
checked the EXP01 residuals by expert-parallel width on NVLink (EP 8 to 48, 125 rows) and found no trend (median log
bias between −0.05 and +0.04). A constant τ_a2a is therefore defensible for a memory-semantic fabric. For Ethernet it
is still unproven. **Fix:** make "GPU-equal overheads with η_mem 0.62" the reference case. Call 20 µs a target and
name the evidence it would need, for example a measured per-layer time on a dataflow ASIC.

**2. Energy, facility and density are left out of the figure of merit.** The chassis gives 0.41× the B300's tok/s per
kW (10.5k at 11.9 kW against 30.3k at 14 kW) and 0.35× its tok/s per rack unit. For a four-year cost I assumed
electricity at $0.08/kWh with a power usage effectiveness of 1.2 (about $3.4k per kW), plus facility capital of about
$11k per kW amortised 4/15 (about $2.9k per kW) `[estimate]`. On that basis the ratio falls from 1.08 to about 0.87,
or 0.95 with electricity alone. In a power-limited data hall, which is the 2026 norm, the per-kW figure is what binds.
**Fix:** report four-year cost per token, including facility cost per kW, alongside the capital ratio, and put tok/s
per kW on the headline slide.

**3. Design and tape-out cost (NRE) and software are not costed.** The 50% silicon margin leaves $328 of gross profit
per chip ($656 price against $328 die plus package), which is $15.7k per chassis. If design, masks, IP licences and the
software stack cost $250M `[estimate]`, that margin breaks even only at about 16k chassis (about 760k chips). With NRE
spread over N chassis and the 13% OEM margin applied, the ratio is about 0.6 at N = 2,000 and about 1.0 at N = 10,000.
The 50% figure is reasonable for a merchant chip, but only at NVIDIA-like volumes. **Fix:** add an explicit
NRE ÷ volume line with a volume sensitivity, and state the volume that the headline assumes.

**4. The GPU price is a street price; the chassis price is a volume cost.** The mid price of $500k sits above
American Compute's volume new-price range of $400–450k (assets/prices.csv, Oct 2026). The chassis is priced
bottom-up at volume. At $425k the ratio is 1.08 × 425/500 = **0.92**, and GPU-equal falls to 0.77. **Fix:** use
$425–460k as the mid, or price both sides consistently, and say which buyer the comparison is for.

**5. Multi-token prediction (MTP) is left out, although InferenceX has measured B300 rows that use it.** The B300 FP4
disaggregated MTP rows give 53.4k tok/s per box at 26 tok/s per user, 43.9k at 42.5 and 12.8k at 95. Interpolated,
that is about 48k at 35 (1.58× the non-MTP 30.3k) and about 37k at 50 (3.9× the non-MTP 9.3k). The contract requires
the strongest GPU, so leaving this out is a fairness gap. I approximated MTP the same way on both sides: 2 tokens
computed per sequence per step, 1.85 accepted, plus one extra layer (`/tmp/rev1/mtp.py`). On that approximation the
best GDDR7 chassis gains 2.06× at 35 and 3.2× at 50. Against the measured MTP B300 the ratio becomes about **1.4 at
35** (up from 1.08) and about **1.3 at 50** (down from 1.61). So the exclusion does not clearly flatter the chassis at
35, but it does at 50, and the approximation is crude. In addition, every B300 DeepSeek row is dated 2026-01-28, so
the "best GPU" runs on 10-month-old software. **Fix:** add speculative decoding to `step_time` (draft depth and
acceptance taken from the MTP rows), use the measured MTP frontier on the GPU side, and record the decision.

**6. The interpolation of the GPU frontier understates the GPU.** For one configuration, TPOT ≈ a + bB, so
throughput is roughly linear in per-user speed. Log-linear interpolation between the sparse Pareto points (only 4 FP4
points between 20 and 60 tok/s) therefore sits below the chord. Linear interpolation gives 31.6k at 35 (+4%) and
10.3k at 50 (+10%). That moves the ratio from 1.08 to about 1.04 at 35 and from 1.61 to about 1.46 at 50.

**7. `ratio_symmetric` (1.71) is not justified.** It scales the chassis up by the GPU's measured ÷ model factor, but
that factor is specific to one B300 run, not a property of the model. For B200 DeepSeek disaggregated, the same
factor is 1.03 at 20, 0.80 at 35 and 1.66 at 50 (`/tmp/rev1/b200.py`). **Fix:** drop it, or show it only as an
upper bound.

**8. Bug: `max_batch` overcounts KV capacity when pipeline parallelism (pp) is used.** With pp > 1, each stage holds
the KV of all pp microbatches, so the per-microbatch capacity is the returned value ÷ pp. The code instead treats the
returned value as the per-microbatch limit. This binds for gpt-oss at 20 tok/s (microbatch 2,442 against a true
capacity of 1,819) and Qwen3-235B at 20 (860 against 767). Re-run with the fix: gpt-oss 3.76 → **3.57**, Qwen3 3.07 →
**2.99**. There is no effect on DeepSeek, where the pp layouts are far from the capacity limit. **Fix:** divide by pp
in `max_batch` (model/gpu_step.py) or in `evaluate`.

**9. The busiest-chip expert load is underestimated with 48-way expert parallelism.** With 256 experts over 48 chips,
`_expected_max_binomial` uses 5.33 experts per chip, but the busiest chip holds ceil(256/48) = 6 (12.5% more expert
bytes). Re-run with ceil: the design case stays at 1.08 (the optimiser moves to 64 chips × 12 GDDR7, where 4 per
chip is exact), and GPU-equal goes from 0.90 to 0.88. **Fix:** use ceil, or model 288 redundant-expert slots.

**10. Each case picks its own chassis design, but a product is one design.** Evaluating the DeepSeek-35 design
everywhere gives 71–100% of the per-case best (median about 91%). Examples: DeepSeek 20 goes from 1.58 to 1.31, Kimi
50 from 4.18 to 3.41, Qwen3.5 50 from 4.40 to 3.74. The headline point itself is unaffected. **Fix:** report
fixed-design ratios. Choosing the maximum over thousands of designs built from uncertain inputs also biases upward.

**11. Physical feasibility is plausible, but power is the hidden constraint.** The chip draws 211 W (77 W compute,
106 W memory, 7 W SerDes, 20 W other). GB202 at its 300 W Max-Q setting delivers about 2× this compute and 0.9× the
bandwidth, so 211 W is credible. But power binds: 500 FLOP/B on 48 chips exceeds 14 kW, so a 30% error in W/TF
changes the winning design. Board area (0.64 m² against 2.0 m²) fits even after deducting the 2–3 U for host and
switch, which the envelope omits. Cooling 12 kW in 10 U needs liquid or B300-class air; the 384 lanes of 112G need a
cabled backplane (costed per lane). KV ingest is about 3 GB/s, trivial. Effect: under ±10% unless W/TF is wrong.
**Fix:** deduct the host and switch rack units; add a ±30% sensitivity on W/TF.

**12. Places where the model is too hard on the chassis (together about +5–15%).** Compute and memory power are
charged at peak; GDDR7 is modelled at 32 Gb/s although 36–40 Gb/s parts exist; the GPU's power is 14 kW where
Supermicro specifies 15 kW; and MTP probably helps the chassis at 35 tok/s (finding 5).

**Checked and found correct:** FP4 (0.5625 B) and MXFP4 (0.53125 B) bytes per parameter; MLA KV of 35,136 B per
token and Llama KV of 163,840 B; per-direction link bandwidth on both sides; pipeline throughput as groups ×
microbatch ÷ TPOT; MLA latent KV replicated within attention-TP groups; die cost ($273 for 500 mm²); and the GPU's
decode-only throughput from Little's law (the reported `output_tput_per_gpu` also counts prefill GPUs).

## Overall judgement

By the preregistered criteria, "conditional" is technically correct. With GPU-equal overheads the ratio is 0.90,
below the 1.5 needed to support the hypothesis. With optimistic overheads it is 1.70, above the 1.0 that would refute
it. The "≥ 0.5× tokens per chassis" half of the support test also fails in every mid-cost DeepSeek setting (0.29–0.40
at 35 tok/s).

The verdict should nevertheless be stated as **"conditional, leaning refute for DeepSeek-R1"**. Correcting the GPU
price to the volume price, adding four-year energy and facility cost, or adding NRE at realistic volume each pushes
the 1.08 design case below 1.0. A sober combination of overheads gives 0.4. Per kW and per rack unit the chassis loses
by about 2.5–3×.

The surviving condition is narrow. It needs all of the following together:
- a custom decode stack with per-layer overhead well below NVIDIA's;
- GDDR7 memory efficiency of at least 0.7;
- Ethernet all-to-all latency matching NVLink;
- volumes above about 10k chassis;
- capital cost, not power, as the binding constraint.

The grouped-query models (gpt-oss, Qwen3, Llama, Qwen3.5) show 2–4×. That is mostly aggregate KV bandwidth per
dollar (98 TB/s for $160k against 64 TB/s for $500k), and it is the more promising condition. But it rests on a
model-only GPU, and its ratio scales roughly with η_mem, so it should be called unverified until it has been checked
against measured B300 or B200 decode-only runs and with MTP included.
