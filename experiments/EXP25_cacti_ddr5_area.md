# EXP25 — can CACTI reproduce the area of a DDR5 die?

Preregistered 2026-12-06 04:04 PT, Codex fallback, before the first CACTI run. Plan G3.

## Question and rule

Can CACTI 7's commercial DRAM model predict the whole-die area of a 16 Gb DDR5 device
after explicitly scaling from a supported legacy process? Can the result distinguish bit
cells, the bank array and its circuitry, and the remaining die allowance? The existing
DDR5 density envelope is based on teardowns. It is the fallback and supplies no fit target.

The primary target is 37.98 mm² for SK hynix 1b DDR5, with 0.00125 µm² per cell
[measured, TechInsights FMS 2025, slide 7]. The second whole-die target is 36.00 mm² for
Micron Y52K, whose area inside the die seals is 35.83 mm² [measured, TechInsights Y52K
teardown]. For its cell scaling use 0.00133 µm² [measured for the 1β LPDDR5 example on the
same FMS slide, process proxy for Y52K]. Compare whole to whole. Cell-only area on the
silicon side is computed from bit count and cell pitch. It excludes spares and routing.
The rest is a residual unless a measured floorplan independently partitions it. Archive
links and source scopes with the result.

Pass the planar whole-die transfer only if the frozen central prediction and the slower
periphery-scaling case are each within ±20% of both whole-die targets, with correct
capacity and finite positive component areas. If it fails, keep the analytic bounds.
Qualifying a component for custom-die evaluation additionally requires a measured
like-scope component. Whole-die agreement alone cannot qualify a separate interface
area or a column timing or energy model. A simple comparison is twice payload-plus-ECC
cell area, the 50% convention in the original CACTI-3DD paper. It never supplies a fit.

## Frozen simulation and area transfer

- Use unedited HewlettPackard/cacti commit
  `1ffd8dfb10303d306ecd8d215320aea07651e878`. The README identifies this as CACTI
  7.0 with CACTI-3DD merged. Run the upstream Micron 1 Gb planar and Samsung 8 Gb
  (four 2 Gb dies) stacked fixtures as build and scope diagnostics. Report their
  area errors against CACTI-3DD DATE 2012 Table III where possible, with the shipped
  Samsung fixture's 50 nm versus the paper target's 60 nm called out. These checks
  do not qualify present-day stacked dies.
- Model an x8 DDR5 organization in single-die commercial DRAM mode at 32 nm
  (native table; no 1b node name as a feature size). Freeze 16 binary Gibit of
  user storage, 32 banks, 8,192 payload bits per row, burst depth 16, 3,200 MHz
  command input as a 6,400 MT/s DDR proxy, 350 K and 512 × 512 payload bits per
  subarray. Fix Ndwl = 16 and Ndbl = 128 with all mux ratios at one. Check the
  reported geometry against the capacity. Freeze 256 and 1,024 subarray rows
  and a native 22 nm run at 512 rows as diagnostics only. The physical layout
  and 22 nm public CACTI table completeness are unknowns.
- Disable CACTI's generic one-check-bit-per-eight ECC. Use the public DDR5
  8/128 check-cell ratio for both anchors, adding the storage area only; the
  decoder and redundant rows are not characterized separately. The built-in
  ECC case at 32 nm is a diagnostic. Infer/validate raw cell area from CACTI's
  reported core and its cell/core area fraction, corroborated by the published
  DRAM table coefficient (32 nm 0.006144 µm², 22 nm 0.001936 µm²).
- Let `s = target cell area / CACTI cell area per bit`. Multiply the raw
  payload cell area by `s`, then add the 8/128 check cells. Scale all non-cell
  area by `s` centrally, by `sqrt(s)` in the slower periphery case, and by
  one in an unscaled stress. Read the bank core from the simulator. For its
  whole-die estimate use CACTI 7's reported extra die allowance (0.65 ×
  modeled cell area, from `io.cc`). Apply the same non-cell multiplier to
  that allowance as to the other non-cell area. The allowance is a heuristic
  for die overhead and supplies no separate estimate of interface area.
- For the 3D check report per-die core and via overhead, with no modern-node
  scaling. Confirm stack capacity and report any fixture drift. The planar
  DDR5 targets have no through-silicon vias.

Budget one niced local job, a two-worker compiler, under one CPU-hour and no GPUs.
Save configurations, unrounded derived data where available, upstream output and
a small rerun driver. These are frozen cases, with no design-space search.
