# EXP23 — Does serial memory attach pay for the die edge it saves?

Preregistered 2026-12-06, Codex fallback, before building or evaluating the comparison.

## Question and decision rule

Can a buffered serial link put the same DDR capacity behind less compute-die edge, and does it
preserve enough attained bandwidth and tokens per four-year dollar to use the saved edge? Treat a
link as a useful **primary-memory** substitution for the reference only if it fits the chassis, uses
less compute-die edge and keeps at least 90% of the direct DDR5 design's attained bandwidth and 90%
of its four-year value on each feasible shared workload. Also report where the serial version turns
a die-edge rejection into an admissible device and which bandwidth, power and cost remain. The
prior is that serial attach can reduce edge per installed GB, that buffer and PHY costs consume
some of that benefit, and that a narrow host link reduces usable bandwidth before propagation
latency matters for a well-pipelined read stream. A passing model case would warrant a measured
endpoint anchor, buffer validation and routing check.

## Fixed method and budget

- Freeze the common reference at 8 compute chips, 12 DDR5-6400 channels/chip, 16 GB/channel,
  120 dense FP8 TFLOP/s/chip and 16 fabric lanes/chip. Compare direct DDR5, a contemporary CXL
  DDR5 endpoint, a separately labelled Gen6 CXL bound and an OMI-style measured-generation
  endpoint. Use documented endpoint DIMMs, port widths and channel rates. Hold installed
  capacity, compute and fabric constant. If a published OMI module lacks an exact capacity or
  uses a different DDR generation, show the capacity-matched engineering counterfactual and
  label it. Keep the endpoint's actual read limit. Compare LPDDR5X with 24 x16 channels of 8 GB
  per chip and GDDR7 with 16 x32 channels of 6 GB (28 Gb/s clamshell) on each of 16 chips with
  60 dense FP8 TFLOP/s and 8 fabric lanes/chip. Installed capacity, aggregate compute and
  aggregate fabric lanes match the reference. The package/parallelism difference stays visible.
- Run the frozen EXP14 search workload set at 35 output tokens/s per user, same MTP policy and
  fitted GPU baseline, using v3 chassis costing and four-year energy. Keep the final corrected
  custom-DRAM, GDDR7 and two-memory search results as native anchors. For each native top design
  ask whether serial DDR can supply at least its local capacity and attained bandwidth fixed at
  that compute-die count and fabric allocation. Use integer endpoints and the minimum endpoint
  count from the bandwidth and capacity inequalities. Report die edge as a necessary check;
  no replacement with different counts is an observed winner. Use a fixed 800 mm² v3 logic-die
  limit and add one edge-pressure case to the paired comparison: 64 fabric lanes per chip.
- For a serial endpoint charge host PHY and protocol block edge, area and power, the memory-end
  controller package, and DIMM power, price, board space and attached capacity. Send reads
  through the minimum of attained DRAM bandwidth, unidirectional payload link bandwidth and
  window bytes divided by load-to-use round trip. Keep host/endpoint port counts, DDR channels
  and DIMM positions distinct, including the bandwidth throttle at two DIMMs per channel.
  Report added and absolute latency, bytes in flight, and equivalent outstanding 64 B reads
  at the unconstrained streaming rate. Use 4/16/64 KiB outstanding per endpoint as a fixed
  sensitivity, 64 KiB centrally. Read allocation is evenly striped across ports. No credit for
  write-side full duplex in the read rate.
- Check low/mid/high endpoint and PHY assumptions with separate bandwidth/latency and
  energy-only stresses. Record evidence and two independent extraction passes for each
  decision-driving vendor document where access permits. Do not treat vendor raw link rate,
  theoretical geometry, module TDP and attained read rate as interchangeable.
- This is a fixed-candidate comparison and a sensitivity analysis. Keep EXP14's archived
  evaluator and rankings reproducible. OpenEvolve is required for a later design-space search.
  Local budget ≤1 CPU-hour. No GPU, no remote compute and no purchases.

### Evidence freeze before running

Use the four-slot Astera Leo topology for Gen5 and three four-channel Leo 2 endpoints per compute
chip for Gen6. Fill four slots per endpoint in both comparisons. Gen5 uses two channels at 2DPC,
Gen6 uses four at 1DPC. The Power10 Redbook confirms that the capacity-matched 16 GB DDR4 DDIMM
exists. One OMI link drives each of the twelve modules. Procurement availability of Leo 2 is
unverified. Gen7 gets a link-only calculation across the same channels. Timing uses the documented
evaluator setting of 0.62 DRAM efficiency, 53 µs per layer and a 1× collective factor. The window
calculation also shows the saturated bandwidth-delay product at nominal DRAM timing.

Supplementary native-design check, added after the central comparison. For every fixed native
design, calculate a floor on serial replacement power using the minimum endpoint count, original
compute and fabric, and the host PHY and endpoint budgets. Exclude DRAM module watts from the
floor. This bounds the alternatives whose edge condition passes.
