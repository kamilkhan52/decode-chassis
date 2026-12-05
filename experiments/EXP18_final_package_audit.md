# EXP18 — Can the final custom-DRAM package close its links?

Preregistered 2026-12-05 (Codex fallback), after the EXP14 search and before this fixed-candidate audit.
Frozen comparison: EXP14's as-run evaluator at `e08e069`, corrected v4.2 at `c3b1c4e`, and the exact
stored v4.2 survivor from `results/EXP14/best_survivor.json` and its archived program.

## Question and prior

Can the archived survivor meet its claimed per-die bandwidth on a standard organic package, and
which constraint fails first when link density drops from the standard's ceiling to a measured
logic-process reference? Expect the v4.2 score to reproduce, the original top candidate to fail,
and the fixed survivor to exceed the modeled logic-die limit at typical density. Expect the
maximum-density point to remain conditional on substrate routing and a DRAM-process PHY.

## Method and interpretation

- Reproduce the stored corrected candidate, four-year value score, held-out result and rejection
  at typical density using v4.2. Decompose the die area into the area from the circuitry and the
  area needed to fit the interfaces along its perimeter. Solve the fixed-design minimum density
  for the perimeter cap analytically and check the remaining placement and power limits separately.
- Reconstruct the evaluator's ring placement for the corrected candidate. Count reachable slots by
  ring, track the shortest possible endpoint and the available reach margin, and check how much
  a fixed bump-to-edge or routing set-back of 0, 0.5, 1 or 2 mm would change the count. Find one
  illustrative allocation of actual standard x32 link footprints if the layout permits it. Count
  high-speed routes with their directions, clock/valid/sideband/repair separately from payload,
  and account for the outward traffic crossing each ring. Use both the UCIe 1.1/2.0 electrical
  layer and the published Ayar Labs 16 GT/s PHY for context.
- For the same 120 GB/s per die, compare continuously sized interfaces with integer x16 modules
  and published x32 geometry at 16, 24 and 32 GT/s. Check the cited 32 GT/s PHY depth and energy
  targets against the original area and provisioned power. Report the declared 48-die survivor
  and its archived lower-density alternative. This is a fixed-design sensitivity and a placement
  calculation, with no architecture search and no change to the v4.2 ranking.
- A reproduced score validates the archive and arithmetic. A necessary constraint failure
  rejects the fixed design for that case. Passing an allocation and geometric bound warrants
  further review. A routed stack-up, package power delivery, thermal analysis and silicon on a
  DRAM process would be needed to establish buildability.
- Update the novelty screen against public prior art and leave the final program, reproducer
  and questions in a brief for the later independent feasibility review. No GPU or remote jobs.
  Local audit budget is one CPU-hour.

## Results

Pending.
