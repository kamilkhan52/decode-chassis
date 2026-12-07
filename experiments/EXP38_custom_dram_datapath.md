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

## Diagnostic added after the first pass

The wide die failed placement even at 120 GB/s, so an uncapped build could not
report power on those arms. Isolate the two limits with a conditional power
calculation. Subtract the reference's full-load memory power from reference
provisioned system power and add the candidate's modeled full-load memory
power at the same compute and fabric. Check the arithmetic on the physical
120 GB/s/24 GT/s control before interpreting the wide arms. This assumes no
additional system power for making a different physical layout; it is a
necessary power screen at the same non-memory load. Also check package reach
at fixed intermediate die densities as an area sensitivity using the 40-die
geometry. These diagnostics cannot qualify a rejected arm.

## Results

[model, `results/EXP38/analysis.json`, `results/EXP38/diagnostics.json`.
The code, envelope and results are checkpointed together.] Both original
leaders reproduce exactly. The explicit 120 GB/s and 16 GT/s reference
matches the archived custom build, search scores, held-out scores and
pre-2025 price sensitivity. The fixed custom chassis holds 1,440 GB and
1,464 FP8 TFLOP/s per logic package throughout. GDDR7 scores 0.5001 search
and 0.4496 held out, and the original custom chassis 0.5243 and 0.4651.
Those modeled scores are used within a family. The serving comparison is
the archived EXP35 Mooncake hook, at 0.5818 GDDR7 and 0.4831 custom times
HGX B300 output tokens/s per four-year dollar [model and sim, AISim,
`results/EXP35/analysis.json`, EXP35 closeout `ebdc1797`].

| Fixed custom substitution | GB/s per die | DRAM die with PHY, mm² | Provisioned kW | First hard failure |
|---|---:|---:|---:|---|
| Reference at 16 GT/s | 120 | 91.36 | 13.964 | Passes |
| Same DRAM core at 24 GT/s | 120 | 91.36 | 14.431 | Chassis power |
| More groups or wider path at 24 GT/s | 120 | 110.27 | 14.799 conditional | Link reach |
| More groups or wider path at 24 GT/s | 135 | 110.27 | 15.284 conditional | Link reach |
| More groups or wider path at 24 GT/s | 150 | 110.27 | 15.768 conditional | Link reach |
| Old HBM-density core at 24 GT/s, zero extra core energy | 150 | 110.27 | 15.307 conditional | Link reach |

Conditional figures apply the same non-memory load with modeled memory
power once placed. The calculation reproduces 13.964 kW and 14.431 kW
on the two physical 120 GB/s controls. Both 16 and 24 GT/s use four x16
modules at 120 GB/s, with 2.286 mm of edge per memory link. At 120 GB/s
the faster link spends another 467 W provisioned, consuming the original
36 W of margin and adding 431 W above the cap. The 24 GT/s control draws
10.432 kW at central inputs and scores 0.5211 search and 0.4623 held out
when unfavorable-energy provisioning is ignored. It therefore fails the
5% performance-per-dollar gate even in that diagnostic.

Expanding either core path cuts effective core density from 0.250 to
0.198 Gb/mm², increasing total die area by 18.91 mm² (20.7%). Mid-case
memory price before attach-yield charges rises from $63.44 to $76.57 per
GB. A 110 mm² die cannot fit all 40 positions within the 21.42 mm
centreline limit even with the allowed 30% logic growth. At the reference
density, the placement occupies 7,955 mm² of the 8,100 mm² envelope and
uses 21.202 mm of reach. In a fixed geometry-only check, 0.24 Gb/mm²
(94.36 mm² per die) already exceeds modeled package size (9,332 mm² and
107.8 mm longest against 8,100 mm² and 105 mm). At 0.22 Gb/mm² it fails
reach. These checks use the evaluator's placement heuristic. A board or
substrate route has not been demonstrated.

At 150 GB/s with fixed compute and fabric, the power cap leaves 4.809
pJ per delivered bit for the whole memory path, including on-package
logic-to-logic movement. Either expansion budgets 7.112 pJ/bit at
unfavorable inputs, a 1.768 kW gap. The old 150 GB/s arm without the
incremental datapath charge still budgets 6.512 pJ/bit, a 1.307 kW gap.
No wider or faster arm passed the hard gates, so the experiment did not
trigger an AISim run. This narrows the problem to area/reach and
electrical power on the fixed configuration. It leaves other die counts,
packages or routed geometries open. The two expansion paths share the
same area and power proxies because the available sources cannot
distinguish their costs.

## Ruling and reproduction

Complete K2 with the two explicit, paid organization choices in the
evaluator. Require one for any searched flat organic-package die above 120
GB/s, and retain historical density-only inputs for fixed rescoring.
Keep the 120 GB/s custom memory reference and the GDDR7 family ruling.
Take the 91 and 110 mm² die footprints into K3 as separate routing cases.

Run `python3 -B tools/exp38_custom_dram.py --recompute`. The script writes
each fixed result atomically and can resume completed cells. The area and
conditional-power figure inputs are in `results/EXP38/figure_data.csv`
and `results/EXP38/diagnostics.json`.

The repeat reproduced all three files byte for byte. The final scored repeat
used 2.86 CPU seconds [measured, `time -p`] and all 219 repository tests
passed [measured, pytest]. No GPU or cluster time was used.
