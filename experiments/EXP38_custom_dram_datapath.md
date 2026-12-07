# EXP38 · Can a wider DRAM core improve the fixed custom chassis?

Preregistered 2026-12-06 PT, Codex research lane, before executing any scoring.
K2 in the Plan. Starting evaluator v5.4 with the EXP33 package rules (repo at the
EXP37 closeout). Public evidence and explicit estimates in `docs/lit/K2_custom_dram_datapath.md`.

## Method and gates

Keep the EXP35 replay leaders and the switched fabric. In the custom 1×2 chassis
keep 18 Gb per die, 40 dies per package, 16 packages, installed FP8 operations/s,
SerDes lanes, and workload and price assumptions fixed. Recompute FLOPs/byte
when changing peak bandwidth so the logic cannot gain free compute.

Add a standard-package option for explicit bank groups and bytes delivered by
each column access. The core ceiling is the minimum of the perfect-interleave
column bound, the existing activation bound, and the product-class bound
(120 GB/s at the reference organization, at most 150 for expanded paths).
The selectable link can impose a tighter bound. Use 4 ns as an optimistic
fixed same-group issue interval, backed by the HBM2 model; report the effect
of 5 ns on the core ceiling separately. Reference 16 groups at 32 B; compare
24 groups at 32 B or 16 at 64 B (ganged 32 B paths) as engineering assumptions,
including their combined cost if used together. Derive density from the old
0.25 Gb/mm² GDDR7-like estimate and the 0.198 Gb/mm² HBM3E check: either expansion
pays the full area-per-bit gap; using both pays both increments. At each
bandwidth pay the same PHY, yield, package and reach rules as EXP33. Add
0/0.25/0.60 pJ/bit of core dynamic energy per full increment (low/mid/high);
this is a sensitivity proxy, with the existing 2.5–3.1 pJ/bit baseline range
setting its scale. Retain legacy entries and require an exact score and
build match for the explicit 120 GB/s reference organization.

This is a fixed substitution, with no optimization over designs. Score GDDR7
and the archived custom leader, 120 GB/s at 24 GT/s without core expansion,
then both individual expansions at 120, 135 and 150 GB/s at 24 GT/s. Include
the old HBM-density 150 GB/s option at 24 GT/s as a zero incremental core energy
control. Preserve hard-gated and uncapped (diagnostic) results. Record charged
die area, density, component costs, payload rate, central and provisioned
power, package screen, and the search/held-out scores, including the pre-2025
DRAM price for feasible arms. Where only power fails, report the watts to
remove at today's fixed compute/fabric and the maximum full-load total memory
energy per delivered bit under the chassis cap. Uncapped steady throughput
may help interpret a rejected arm and cannot promote it.

Require the original package, reach, chassis 14 kW and cooled-device gates
and at least 5% within-family search improvement with no held-out regression
before replaying a modified design. Replay at most one surviving arm, using
the EXP35 Mooncake traces and hook. For a family-ruling change its corrected
score must exceed GDDR7's archived 0.5818×; report B300 parity separately.
Unqualified arms leave the earlier family ruling in force. This is a model
test of prior bounds, with no device design validation or new simulation
calibration. No GPU; under 1 local CPU-hour [estimate].

Prior [estimate]: the fixed custom chassis is within 0.1 kW of the power
cap, so the 24 GT/s PHY and extra memory traffic may block the substitutions
even if the column paths and floorplan pass.
