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

## Results, 2026-12-06

**None of the three fixed serial designs meets the 90% primary-memory rule.** Gen6 CXL is the
closest. It uses 14.4 mm of memory-interface edge versus 60.0 mm for direct DDR5 and retains
85.7% of its modeled streaming bandwidth. It gives 0.77–0.78× the direct design's tokens per
four-year dollar across the three workloads both serve at 35 output tokens/s per user. Results
are [model and estimate], using `results/EXP23/comparison.json`, model/runner commit `ae83956`.

| Fixed attachment | Memory die edge per chip (mm) | Die area (mm²) | Attained streaming (TB/s per chassis) | Chassis power (kW) | Purchase price (USD thousands) | Tokens per four-year dollar vs direct DDR5 |
|---|---:|---:|---:|---:|---:|---:|
| Direct DDR5-6400 | 60.0 | 368.6 | 3.05 | 2.69 | 96.33 | 1.00 |
| CXL Gen5, DDR5 | 11.52 | 124.7 | 1.14 | 3.03 | 98.37 | 0.25–0.26× |
| CXL Gen6, DDR5 | 14.4 | 137.4 | 2.61 | 3.26 | 100.70 | 0.77–0.78× |
| Power10-style buffered DDR4 | 23.04 | 152.1 | 1.52 | 3.07 | 102.58 | 0.37–0.38× |
| Direct LPDDR5X | 28.8 | 139.4 | 2.29 | 2.02 | 81.06 | 0.83–0.85× |
| Direct GDDR7 | 72.0 | 481.9 | 17.78 | 3.55 | 88.65 | 4.11–7.75× |

All six rows install 1,536 GB, provision 960 FP8 TFLOP/s and use 128 fabric lanes. GDDR7 puts
those resources on sixteen chips. The others use eight. Ratios use DeepSeek-R1, DeepSeek-V3.2 at
128k and Qwen3-235B. Among these fixed designs only GDDR7 meets the Llama-70B speed target, so
there is no direct-DDR denominator for Llama. The strongest modeled fixed design, GDDR7, gives
0.069–0.263× tokens per four-year dollar versus the search evaluator's B300 reference over all
four cases. The measured B300 frontier is used where it has coverage. These fixed chassis
isolate the attachment choice and carry much less compute than the earlier optimized chassis.
Do not use them to revise the project's overall B300 comparison.

### What caps the fixed serial designs

| Link | DIMMs/channels per endpoint | Peak read-direction serial (GB/s) | Effective link payload cap (GB/s) | Streaming payload per endpoint (GB/s) | Added / total read RTT (ns) | Minimum bytes in flight at the modeled rate | 64 B reads in flight |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gen5 x16 | 4 / 2 | 64 | 52.0 | 47.62 | 125 / 239 | 11,381 | 178 |
| Gen6 x16 | 4 / 4 | 128 | 108.8 | 108.8 | 125 / 239 | 26,004 | 407 |
| OMI x8 | 1 / 1 | 32 | 28.8 | 15.87 | 10 / 124 | 1,969 | 31 |

[Model and estimates, same result.] At 64 KiB per endpoint Gen5 and OMI are capped by attained
DRAM. Gen6 is capped by link payload. At 4 KiB both CXL cases fall to 0.41 TB/s per chassis while
OMI stays at 1.52 TB/s. At 16 KiB Gen5 is back at 1.14 TB/s and Gen6 reaches 1.65 TB/s. This
isolates latency's effect on achievable streaming under a finite outstanding window, with no
extra latency charge per token. It gives no guarantee that sparse or dependent reads sustain that
window. The 64 B numbers express the byte budget as equivalent line requests. Coalescing, read
credits, bank conflicts and loaded latency need measurement.

Modeled raw bandwidth density is 0.133, 0.213 and 0.133 Tb/s/mm for the Gen5, Gen6 and OMI host
ports, respectively. After link overhead the modeled caps are 0.108, 0.181 and 0.120 Tb/s/mm.
Host PHY power uses 7.0, 5.5 and 5.5 pJ/bit for local lane pairs. The memory endpoints add an
estimated $150/$225/$75 and 18/25/5 W each, with separate DIMM costs and power. The hardware
evidence, package sizes and uncertainty are in `docs/serial_memory_attach_sources.md`. Gen5's
midpoint uses a class-level 52 GB/s result from Melody, then explicitly accounts for sharing two
channels among four DIMMs. OMI is a primary-memory technology anchor using the older DDR4 speed
of the real 16 GB module. The model uses a common per-GB price proxy to isolate the interface.

With the same installed DDR5-6400 channels, Gen6 needs at least 114.28 GB/s effective reads per
endpoint, or 89.28% of raw, to pass the 90% bandwidth gate. The favorable payload/latency inputs
give 2.83 TB/s against 3.05 TB/s direct and pass that gate by themselves. The central design loses
on four-year value as well. A 128 GT/s Gen7 link could in principle reach all 381 GB/s per chip
in this channel layout. This is a link arithmetic bound and assumes unconstrained transport
concurrency and the same memory channels. It carries no estimated power, price, timing or
controller availability.

### Where edge matters

At 64 fabric lanes per chip and unfavorable footprint inputs, the direct DDR5 design needs
116.4 mm of total die edge and at least 1,172 mm² of logic area against the 800 mm² limit.
The Gen6 form fits the model at 67.2 mm, 391 mm², 5.94 kW and 2.00 TB/s across the chassis.
The 14 kW and 10U constraints leave substantial room in that fixed engineering case, but the
area/routing check is a perimeter bound. At typical footprint inputs, even direct DDR5 passes
the same 64-lane stress. These are stress cases, with no assumed workload gain from the larger
fabric. At the nominal 16-lane setup, Gen6 needs 3.26 kW and roughly $101k, against 2.69 kW and
$96k for direct DDR5. Its four-year cost per attained GB/s is $46.43 against $37.16.

| Archived design | Attained GB/s on each chip | Minimum Gen6 x16 endpoints per chip | Gen6 edge floor incl. fabric (mm) | Gen6 chassis power before DIMMs (kW) | Preferred native attach |
|---|---:|---:|---:|---:|---|
| Best custom DRAM | 3,571 | 33 | 166.3 | 22.5 | Custom high-bandwidth links, pending physical package review |
| Best GDDR7 | 1,190 | 11 | 56.8 | 18.9 | Direct GDDR7 |
| Best two-memory design | 1,458 | 14 | 69.8 | 28.9 | Native custom DRAM plus GDDR7 within this replacement test |

The Gen6 endpoint counts use the favorable topology of four populated channels at 1DPC and
central port throughput. The 96.2 mm maximum edge rejects only the first case on Gen6, and the
power bound rejects all three before DIMM watts. For the fixed GDDR7 leader, Gen5 barely clears
the edge bound at 92.3 mm, with a 24.4 kW power floor. OMI fails the edge bound for all three.
Direct DDR5 would need at least 38/46/113 channels on the respective GDDR7, two-memory and
custom designs, and LPDDR5X at least 101/123/300 x16 channels. Only the GDDR7 native case can
match its bandwidth inside the 16-channel direct GDDR limit. The two-memory bound requires
both pools' summed installed bandwidth and capacity. It is a replacement ceiling test, not a
re-score of how its workload divides bytes between memories.

**G4 implication.** Keep CXL as a candidate for sparse reads or capacity behind a streaming
primary memory under the separate G4 input/credit and power guards. Gen6 is a fixed alternate for
edge pressure, with a model label and hardware availability caveat. Keep direct interfaces as
primary-memory references. No new search ran.

**Verification.** The frozen runner completed in 1.29 seconds elapsed, 1.26 CPU seconds
[measured, macOS time]. It uses the B300 reference cache and matches the layout model's memory
bandwidth against an independent per-endpoint formula. The suite passed 172 tests [measured,
pytest], including directionality, 2DPC, price/power, window cap and base and speculative decode
timing. Run `python3 -B tools/run_exp23.py` from the repo root. No GPU or external compute was used.
