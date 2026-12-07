# EXP39 · Can the two archived chassis layouts fit their links?

Preregistered 2026-12-06 PT, Codex research, Plan K3. This is a fixed geometry and
channel sensitivity on the two OpenEvolve EXP35 traffic leaders and the EXP37
links. It does not change the evaluator, topology or workload timing.

## Method, budget and gates

- Put eight compute trays in the bottom 8U, one switched or spare fabric tray
  above and one host/service tray at the top. Use one 432 × 700 mm PCB per tray,
  across 19-inch rack rails, and 44.45 mm tray pitch. Use four package sites
  across each GDDR7 tray and two across each custom tray. Include the service
  volume, and keep host connections, coolant, power and cable volumes explicit.
  This is an infrastructure allocation, with neither cold-plate CAD nor volume
  allocated to a redundant switch. The front panel is y = 0. Fix the coordinates
  before computing channel results. No GPU and under one local CPU-hour [estimate].
- Enumerate each EXP37 physical edge once, retaining the exact lane count and
  wrapping of that topology; enumerate chip-to-switch paths separately. For
  cables, use local socket escapes to detachable flyover launches, then use
  a rear cable plane for inter-tray runs. Row-local links use an in-tray cable
  guide. Export every path with length on the PCB and in twinax, connector and
  via counts, lanes and one-way propagation delay. Include a PCB-only backplane
  diagnostic on the same geometry. Quantify how much of the rear tray cut the
  fabric cables consume before adding power, coolant and host cables. Report
  lane conservation and integer fanout, including the switch endpoint.
- Compare cabled 112G loss against the archived public IEEE 28 dB backplane
  objective at 26.56 GHz as a common engineering screen. Bound trace, cable,
  transition and via losses; use a 2 dB reserve on budget after the losses.
  A topology screens in only if all links have nonnegative margin through that
  reserve at central assumptions. Also identify the stressed failing links and
  the shortest routes that screen at the 11.5 dB PHY reference. Do not infer
  compliance, retimer choice or price from a scalar budget. An explicit route
  that fails the stress case needs a channel model or a different construction
  before incorporation in the evaluator. Report a PCB-only central control.
- Put 16 GDDR7 clamshell channels around the GDDR7 compute package, physically
  counting devices on both sides. Compare with 12 direct DDR5 RDIMMs and an
  equal-slot configuration with three PCIe 6 x16/CXL controllers and four DDR5
  RDIMMs per controller, using EXP23's 1-DIMM-per-channel case. Export endpoints,
  local data-path lengths and propagation. Apply only relevant sourced
  reference limits; mark a board class unqualified where no transferable limit
  is available. Show layer allocation and cut capacity as a planning proxy,
  including the duplicate GDDR7 load and the 80-bit/ecc DDR5 lane cost. The DDR
  boards are per-chip reference fixtures, outside both leader scores.
- Export all assigned ports and die coordinates for the 40-site EXP33 package,
  with octilinear paths, and reproduce its longest centreline to 0.001 mm using
  the same chiplet boundaries, port reservations, bump depth and 0.5 mm margin.
  Overlay the EXP38 110.27 mm² dies at those fixed sites, holding facing edges
  in place, and show the collisions, outline excesses or both. Test the existing
  EXP38 re-placement outcome independently of the overlay. Neither a passing
  distance nor a drawing can establish multilayer routability. Report exactly
  what the geometry certifies, with the remaining channel and mechanical checks.
- Deliver deterministic CSV/JSON route and drawing data, with figures from these
  data. Any proposed timing change needs a separate fabric calibration and
  replay. Prior [estimate]: cable routing can cover the longer torus wraps,
  while a predominantly PCB path and the enlarged DRAM sites will be harder.
