# EXP20 — price the slowest attention group in the Qwen3 replay

Preregistered 2026-12-05 06:30 PT, Codex fallback, before any EXP20 run.
Plan 4.3 follow-up. Inputs frozen at `03a14ba`; simulator source base `b7bd9b98`.

## Question and prior

How much of the Qwen3-235B-A22B FP8 serving adjustment survives when the chassis waits for its slowest attention
group at each decode step, as the B300 replay already does? EXP17 reported 1.03–1.37× [sim, AISim] with a
single mean context for the chassis. The tensor-parallel B300 diagnostic put the uniform comparison at
0.88–1.06× [sim, AISim, `results/EXP17/part_b.json`]. We expect the incremental penalty to be larger on
Mooncake, where the prompt lengths vary widely.

## Frozen paired design

- Use EXP17's four 2,000-request windows, both original chassis lookup tables, the same prefill pool and KV
  transfer, and the same concurrency brackets and steady-window goodput under median time per output token
  ≤ 1000/35 ms. Report p90 separately. Recompute the uniform/TP8 diagnostic from archived selected cells
  and reproduce selected B300 cells using the updated build. The primary GPU denominator is the original
  eight-way attention data-parallel timing and scheduling, including the original mean-length controls.
- For each frozen chassis, use AISim's synchronous attention groups with rank-local fixed KV capacity.
  Verify the group counts against each table's chips per replica and chips per attention group. Keep
  the total KV budget within one block per group of the frozen capacity. Run both modes on the exact
  same grouped scheduler and on the original traces and their mean-length synthetic controls.
- The balanced timing control reads the frozen table at total scheduled batch and batch-weighted context.
  For the slowest-group arm, add the time to stream the longest group's excess logical KV tokens above
  the mean per group. Derive the linear FP8 grouped-query attention coefficient from the frozen table's
  context slope and confirm it across the entire grid. Keep the other step components at their original
  replica-wide batch. Idle groups count toward the mean. Check with synthetic provider cases that equal
  KV totals reproduce the control, and the penalty grows with skew. No speculative decoding or changes
  to throughput from expert, collective or projection load imbalance are included.
- Compare the paired goodputs, the trace ÷ synthetic factors, and the serving adjustment
  `(chassis trace ÷ chassis synthetic) ÷ (B300 trace ÷ B300 synthetic)`. Also report absolute AISim
  decode-server goodput ratios and their purchase-price and power-budget equivalents at the frozen build
  inputs and B300 price range. Separate those direct simulator ratios from projections that multiply the
  existing steady-state model by the adjustment. The B300 model anchor is the archived
  `results/S1/gpu_ref.json` Qwen reference. Cost and power exclude the shared prefill pool and facility costs.
  Power-budget ratios are provisioning comparisons. The traces do not supply measured power.
- Keep selected points, the first failed points, completed request counts, and enough run metadata to
  audit batch and context coverage. Check for changed scheduler behavior by comparing the new grouped
  balanced arm with the old pooled results. Treat windows with less than half their time inside the
  steady window or with operating points outside the table grid as diagnostic.

## Decision rule and budget

An adjustment in [0.90, 1.10] on every primary trace supports carrying the steady-state ratio forward for
these designs. A value below 0.90 or above 1.10 flags a traffic-specific change, and a paired relative
goodput drop over 10% indicates materially uneven group work. Report failures and mixed results by trace
and design, with no aggregation across models. No design search is involved. Budget two niced build jobs
and one niced Mac replay process, at most two Mac CPU-hours, no GPUs or paid compute.

## Longer-window sensitivity registered 2026-12-05 06:38 PT

The exact B300 reproduction showed that the selected original Bailian chat and coding cells spend
0.306 and 0.356 of simulated time in the steady window [sim, AISim, `results/EXP20/gpu_dep8/runs/`].
These cells fail the preregistered half-window rule. Retain both original results as diagnostics.
Before inspecting the paired Bailian result and before running the extension, fix the extension to
the **first 8,000 consecutive requests** from each of the same cleaned public CSV files named in EXP15.
Use the same converter and confirm that the first 2,000 converted rows match the original input byte for
byte. Rerun both grouped chassis timings and the original B300 data-parallel timing. Recompute the
synthetic controls at the longer window's mean lengths. Use the original search starts, metric and
half-window rule. This is a length and sample sensitivity within the same trace families. Report it
alongside the original Bailian diagnostics and keep the original Mooncake results primary.

## Results, through 2026-12-06

Charging the slowest attention group removes the apparent Qwen3 traffic advantage.
The GDDR7 chassis ends within the 0.90–1.10 adjustment band on both Mooncake traces
and both longer Bailian traces. The custom-memory chassis falls below 0.90 in
Mooncake chat, Mooncake tools and longer Bailian coding. Its longer Bailian chat
result also falls below 0.90 and fails the steady-window rule [sim, AISim,
`results/EXP20/analysis.json` and `results/EXP20/bailian_extended/analysis.json`].

| Traffic | GDDR7 adjustment, even → slowest | GDDR7 trace goodput, slowest ÷ even | Custom-memory adjustment, even → slowest | Custom-memory trace goodput, slowest ÷ even |
|---|---:|---:|---:|---:|
| Mooncake chat, original | 1.257 → 0.920 | 0.715 | 1.260 → 0.662 | 0.505 |
| Mooncake tools, original | 1.372 → 0.995 | 0.715 | 1.263† → 0.735 | 0.568† |
| Bailian chat, longer | 1.120 → 1.004 | 0.897 | 1.024† → 0.829† | 0.794† |
| Bailian coding, longer | 1.140 → 1.010 | 0.870 | 1.177† → 0.833 | 0.707† |

† Diagnostic. The balanced custom-memory timings in Mooncake tools and longer
Bailian coding, and both custom-memory timings in longer Bailian chat, spend less
than half the replay in the full-system window. Compare the two timing arms as a
qualified pair only when both qualify. The slowest-arm adjustment has its own
qualification. For GDDR7 alone, all four pairs qualify and the step-time penalty
reduces real-trace goodput by 10.3–28.5%, even where dividing by the synthetic
control still keeps the B300-relative adjustment near one [sim, AISim, same files].

The original pooled adjustments were high because the chassis paid for mean
context while the B300 waited for its busiest group. Keeping the old balanced
timing while switching only to the grouped scheduler reproduces the original
Mooncake chassis goodputs within 0.2%. The slower arm also changes the synthetic
control slightly. Variation in batch occupancy across attention groups can
produce unequal work even when context lengths start equal. The effect here
includes only the modeled extra KV reads and existing scheduler, with expert
imbalance and speculative decoding still outside the experiment [sim, AISim].

The selected long-window B300 cells spend 53.4% and 61.2% of simulated time in the
steady window on chat and coding, compared with 30.6% and 35.6% for the original
windows. All selected real-traffic runs complete the full trace and satisfy the
median limit. Among qualified slower-arm chassis points, the 90th-percentile
time per output token is 28.71–30.30 ms. The selected B300 cells give
28.85–30.04 ms across those four displayed windows [sim, AISim, same files].

Among qualified slower-arm cases, the projection obtained by adjusting the
existing steady-state model gives 0.20–0.22× B300 throughput, 0.54–0.59×
throughput per mid purchase dollar and 0.26–0.29× per budget watt for GDDR7.
Custom memory gives 0.27–0.35×, 0.42–0.53× and 0.37–0.46×. Direct ratios
from AISim are separately archived and are more favorable to the chassis.
They inherit its B300 timing bias and do not replace the projections
[model and sim, `projected_ratios` and `aisim_ratios` in the result files].

The longer replay ran locally in one detached AISim process after two launcher
fixes. The first command pointed to a missing interpreter; the second added an
outer nice level to a simulator process that already increases its niceness.
The completed run used 415 CPU seconds and no GPUs [measured, detached replay log].
The original analysis was then regenerated from cached runs, adding the GPU
window-qualification flag and reproducing every numerical result. Both analyses
record source-window hashes and the selected and failing chassis cells.
