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

## Result (2026-12-08, Claude research; tool `tools/exp39_routing.py`, config `data/exp39_routing.yaml` committed in d9148dad before any channel result)

Implementation note. The preregistering Codex session left an incomplete enumerator and the fixed geometry
(`data/exp39_routing.yaml`, auto-committed 19:19 on 6 Dec). This session replaced the enumerator with a complete tool
and kept that config unchanged as the primary geometry and loss allocation. Map choice for mesh and torus is geometric
only (shortest longest twinax among the preregistering session's map and folded-ring variants), fixed before losses
are read. Rerun: `python3 -B tools/exp39_routing.py` (seconds; 0 GPU). Tests: `tests/test_exp39_routing.py` (4 pass).

**Package (preregistered reproduction passes).** The exported 40-site EXP33 package reproduces the evaluator's longest
centreline, 21.2024 versus 21.202 mm (within 0.001 mm), with 0 overlaps and 0 spacing violations for the 91.36 mm² dies.
Holding each link edge and site centre, the EXP38 110.27 mm² die (7.43 × 14.85 mm) gives **28 overlapping die pairs**
(0.333 mm radial overlap of ring 0 into ring 1), 32 spacing violations under 1 mm, and an outline of 103.1 × 81.9 mm =
8,441 mm², over the 8,100 mm² substrate limit (side 103.1 ≤ 105 mm). Independent re-placement with the evaluator's
floorplan fails at 40, 38 and 36 dies and passes at 34 and 32, confirming EXP38's outcome [model, `results/EXP39/package.json`].
The geometry certifies centreline distance, die non-overlap and outline size; it does not certify multilayer substrate
routability, crosstalk, power delivery or warpage.

**Fabric routes.** Every EXP37 edge is enumerated once with its lane count; lane links match EXP37 in all six direct
cases, each chip stays within its 12 (GDDR7) or 24 (custom) lanes, and the switched case uses 384 of one 512-lane switch's
lanes, 96 per launch bank. Longest twinax runs: switched 0.88–0.90 m, mesh 0.57–0.62 m, folded torus 0.62–0.72 m,
full-mesh groups 0.91–0.93 m. Folding the torus ring shortens the GDDR7 torus's longest run from 0.87 to 0.62 m.
One-way propagation is at most 5.3 ns, 0.5–1.06% of the 0.5–1.1 µs hop assumed in EXP37 (corrected 2026-12-11; was "under 1%") [model, `results/EXP39/channel.json`].

| Topology | worst loss, central (dB) | central → unfavourable (dB) | links failing at unfavourable | EXP37 assumed (dB) |
|---|---|---|---|---|
| GDDR7 switched | 23.9 | 14.9–35.2 | 32/32 | — |
| GDDR7 mesh | 19.2 | 11.7–28.6 | 28/52 | 10.2 |
| GDDR7 folded torus | 19.7 | 12.1–29.3 | 32/64 | 23.4 |
| GDDR7 full-mesh groups | 22.8 | 14.3–33.7 | 72/112 | 17.0 |
| Custom switched | 22.3 | 13.8–32.9 | 16/16 | — |
| Custom mesh | 17.8 | 10.8–26.5 | 12/24 | 10.2 |
| Custom folded torus | 18.8 | 11.5–27.9 | 16/32 | 14.6 |
| Custom full-mesh groups | 20.7 | 12.9–30.5 | 36/56 | 17.0 |

Screen (preregistered: 28 dB less a 2 dB reserve, with the config's packages charged): **all eight cabled topologies
screen in at central inputs** (minimum margin 2.1 dB, GDDR7 switched) and **all fail on some links at unfavourable
inputs**. With rear blind-mate connectors for serviceability, four GDDR7 switch spokes fail at central inputs (26.9 dB).
The **PCB-only backplane fails** at central inputs on every link that leaves its tray (42–59 dB worst). No link meets the
11.5 dB short-reach PHY reference with the reserve at central inputs. At favourable inputs 64 of 260 GDDR7 links and 24 of
128 custom links do, all inside one tray. EXP37's mesh assumption (one 0.22 m grid pitch, 10.2 dB) was optimistic. Inter-tray
neighbours route through the rear harness and lose 17.8–19.2 dB. Its torus-wrap assumption (23.4 dB) was pessimistic once the
ring is folded.

*Post-hoc, after sourcing (`docs/lit/K3_routing_sources.md`).* The 802.3ck 28 dB backplane objective is ball to ball
(TP0–TP5) and excludes the packages, so the preregistered screen is conservative by twice the package loss. With the
sourced values (PCB 1.0 dB/in, 30 AWG twinax 7.1 dB/m, launch 0.7 dB, via 0.6 dB) on that basis, every cabled link in all
eight topologies passes at unfavourable inputs. The minimum margin is 7.0 dB without blind-mate connectors and 2.0 dB with them (GDDR7 switched; corrected 2026-12-11 after the deck review recomputed it with the tool's formula, 2 × 2.5 dB of mates).
The PCB-only backplane still fails on every inter-tray link at central inputs [model and paper].

**Rear volume.** Direct fabrics put at most 72 twinax pairs through a compute tray's rear (0.06–0.13 of a GB200 NVL72
switch tray's 576 pairs [estimate]). The worst tray boundary takes 0.25–1.3% of the rear harness's plan area. The single
switch tray needs 768 pairs, 1.33× the NVL72 switch tray, and 8.1% of the harness area at the boundary below it. Every
51.2 Tb/s switch box found is 2U [vendor spec]. The switched chassis is therefore the dense case. It needs either a 2U
switch tray (the host tray must shrink, or the chassis grows to 11U) or rear connector density beyond the NVL72 reference.
Fabric escape fits the layer-allocation proxy everywhere: 24 or 48 pairs per compute chip against 60 or 120, and the switch
768 against 960 [model, planning proxy].

**Memory boards (per-chip reference fixtures, outside both scores).** GDDR7 clamshell: 16 channels, 32 devices (16 per
board side). The device-trace run is 34–39 mm and the footprint 98 mm against a 108 mm site pitch. Parallel-wire demand
is 272 mm-layers against an escape of 1,056. Unqualified: no transferable public GDDR7 length limit. Direct DDR5 with 12
RDIMMs: the longest data-bit run is 161 mm, command/address 178 mm, and the fixture is 250 mm wide. 10 of 12 slots exceed
the config's 101.6 mm data guide, which has no public basis (sourcing found only an FPGA 4.5 in rule). Unqualified. CXL:
three PCIe 6 x16 controllers. The longest PCIe run is 236 mm, with 18.7 dB central and 29.3 dB unfavourable loss against
32 dB pad to pad with a 2 dB reserve, so it passes at 0.7 dB margin. The controller-to-DIMM data run is 107 mm. The compute
package routes 96 PCIe pairs instead of 1,488 parallel DDR5 wires [model, `results/EXP39/memory_boards.json`].

**Ruling.** Supported in part. Every fixed fabric in both G5 leaders, including the switch, has an explicit cabled
route inside the 10U envelope that meets the central screen. On the sourced ball-to-ball reading it also meets the
unfavourable screen. A PCB backplane does not work. EXP37's fabric timing and lane counts need no change, and K1's
conclusion stands: keep the switched reference. The EXP38 enlarged die cannot use the fixed sites: it collides and exceeds
the outline. The switched chassis's one switch tray carries 1.33× NVL72's per-tray cable density and may need 2U. Nothing
here changes any evaluator score, so there is no replay and no evaluator change. Next: carry the tray and harness
allocation into the evaluator's mechanical cost (switch tray height) and run a link-level channel model on the four
longest route classes before treating unfavourable-case margins as settled.
CPU: about 0.01 CPU-hours [measured, wall time]. GPU 0.

**Post-hoc desk check on the switch tray (Plan K3b(a), not preregistered; no score changes).** Compute trays draw about
1.1 kW each (GDDR7: 10.56 kW less the 1.2 kW host and the 0.58 kW switch, over 8 trays; custom 1.05 kW) [model, evaluator
`build_design`]. Three ways to relieve the 768-pair switch tray, all within 10U: (A) host CPU and NICs onto one compute
tray (about 2.3 kW in 1U, below the ~5.6 kW/U of NVL72 compute trays [envelope `power_per_u` note]). That frees a second
1U fabric tray, and the switch lanes split into two trays of 384 pairs (0.67× NVL72). (B) Two package rows per compute
tray (about 2.2 kW/U in four trays), freeing 2U for a standard 2U switch box. Front-row cables then pass the rear row
through a 10 mm gap on GDDR7 trays (98 mm footprints at 108 mm pitch), which is tight. (C) Keep 1U at 1.33× NVL72's pair
count. These pairs run at 112G rather than NVL72's 224G, which may allow denser connectors [estimate]. Option A costs
nothing in the model if the switch silicon is priced per lane. Two half-used 51.2 Tb/s switch chips cost more if priced
per chip, and no public chip price exists. K3b(a) stays open for that price basis. The evaluator's board-area rule
(0.42 of 2.0 m² used by the GDDR7 leader) does not bind any of the three.
