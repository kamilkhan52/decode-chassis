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

## Results, 2026-12-06

**The planar transfer fails.** CACTI predicts 55.43 and 58.97 mm² with the central
scaling, 45.9% and 63.8% above the measured dies. Slower periphery scaling raises the
predictions to 95.11 and 98.85 mm². All four errors exceed the preregistered 20%.
The 22 nm starting point and the shorter and longer subarrays fail in the same
direction [sim and measured, CACTI 7 and TechInsights, `results/EXP25/analysis.json`].

| 16 Gb DDR5 die | Whole die [measured], mm² | Data and check cells [estimate], mm² | Bank circuits [sim and estimate], mm² | Die allowance [sim and estimate], mm² | Predicted whole die [sim and estimate], mm² |
|---|---:|---:|---:|---:|---:|
| SK hynix 1b | 37.98 | 22.82 | 18.65 | 13.96 | 55.43 |
| Micron Y52K 1β | 36.00 | 24.28 | 19.84 | 14.85 | 58.97 |

In the central run the simulated bank core, which includes cells and bank circuits,
already exceeds the measured whole die (41.47 and 44.12 mm²). The modeled die-wide
allowance rises above that core. The available area above the required bit cells is
15.16 and 11.72 mm² in the two measured outlines, including every circuit, wire, seal
and spare outside the nominal cell count [sim and estimate, same result]. The 50%
analytic cell-share rule also overestimates both dies, at 45.63 and 48.55 mm²
(+20.2% and +34.9%). Setting the simulator's die-wide allowance to zero after
seeing the data could make one whole-die result look close, but core and whole-die
areas represent different objects. The public report describes a measured
floorplan with component dimensions behind access controls. The two public
outlines cannot isolate a DDR5 interface area or verify a bank-circuit area.

The old Micron DDR3 fixture reproduces 101.99 mm² versus the paper's measured
100.22 mm², 1.8% high. The upstream four-die 50 nm Samsung fixture reports
85.08 mm² per die, including 60.59 mm² of core before adding 0.235 mm² of
through-silicon vias. The paper's 98.1 mm² target is a different 60 nm case, so
that comparison is a build diagnostic [sim and paper, `results/EXP25/`, DATE 2012
Table III]. The DDR5 configurations contain one die and omit via area. The
3,200 MHz input is the simulator's DDR clock, which its burst timing doubles
for the transfer rate. This experiment qualifies neither timing nor energy.

**Decision.** Keep measured whole-die density bounds and the existing independent
package and interface constraints for G4. Retain CACTI's output as a diagnostic.
Replace the secondary SK hynix area and cell-size links with the original public
report. Revisit component estimates with a measured floorplan and matched
process inputs. The SRAM portion of CACTI 7 needs a separate macro anchor before
it can affect search scores.

### Sources and rerun

- [measured, TechInsights FMS 2025 slide 7, teardown results](https://files.futurememorystorage.com/proceedings/2025/20250807_DRAM-304-1_Jeongdong-Choe_Short-version.pdf#page=7).
  The SK hynix outline dimensions, 6.47 × 5.87 mm, independently reproduce 37.98 mm².
  The slide associates the Micron cell with a 1β LPDDR5 die. SK hynix's separate
  [public floorplan description](https://www.techinsights.com/blog/sk-hynix-h5cg4xbx-d1b-ddr5-dram-memory-floorplan-analysis)
  identifies H5CG4XBX in the H5CG48BHBD-X030 package.
- [measured, Micron Y52K primary teardown](https://www.techinsights.com/ja/node/57875).
  Multiplying the full 6.35 × 5.67 mm dimensions gives 36.00 mm². The seal-to-seal
  area is reported separately and the sealed outline was not used in the gate.
- [vendor spec, Micron DDR5 core datasheet, on-die ECC](https://www.avnet.com/wcm/connect/2f26a223-3e44-46f9-bf91-cfb1c5889cd0/micron-ddr5-dram-datasheet.pdf?MOD=AJPERES#page=145).
  An x8 device uses eight stored check bits per 128-bit word. Applying the storage
  ratio to SK hynix is an explicit assumption. Subarray dimensions are fixed estimates.
- [paper, Chen et al., CACTI-3DD, DATE 2012, Section III and Table III](https://past.date-conference.com/proceedings-archive/2017/pyear/PAPERS/2012/DATE12/PDFFILES/02.3_1.PDF#page=6).
  [sim, CACTI 7 implementation](https://github.com/HewlettPackard/cacti/tree/1ffd8dfb10303d306ecd8d215320aea07651e878).
  See `subarray.cc` for ECC, `Ucache.cc` for core area and via accounting, and
  `io.cc` for the die allowance. The area extracted from the simulator has its
  original print precision and the derived numbers are rounded here.

AppleClang stopped on legacy literals in C++11 and on a constructor redeclaration
in C++98. GCC 13.3.0 from the local EXP24 Ubuntu toolchain built the unchanged
source. The archived upstream configurations omit fields used by the merged
release. The driver supplies the bundled generic off-chip and capacity settings
for the file entry point, corrects the stack fixture's second UCA line to NUCA
and leaves the core experiment settings fixed. Undefined-behavior checking showed
that this entry point reads the via projection before initializing it, and the
unrelated MemCAD optimizer reads outside array bounds after printing the die results.
For independent verification, the driver calls the original 3DD positional entry
point with explicit via options and without MemCAD. It zero-fills otherwise unused
legacy heap inputs for the sanitizer and halts on a sanitizer diagnostic. Every
reported area, stack geometry and capacity matches between the two entry points.
The seven cases and all saved output files reproduced exactly on a second invocation
[measured, tool logs and `results/EXP25/`].

Run in an aarch64 Linux shell with GCC 13, GNU make, Git and Python 3. Use a clean
checkout of the pin under `ext/cacti7`. Override the upstream x86-only compiler
flags at build time. Build separately or remove just the tool's object directory
between the two builds.

```sh
make -C ext/cacti7 -j2 opt NTHREADS=1 CXX=g++ \
  CXXFLAGS="-O2 -std=gnu++98 -DNTHREADS=1 -Wno-unknown-pragmas"
cp ext/cacti7/cacti ext/exp25-run/cacti-linux
# In a fresh copy of the same checkout, build the second executable.
make -C ext/cacti7-sanitized -j2 opt NTHREADS=1 CXX=g++ \
  CXXFLAGS="-O0 -g -fno-omit-frame-pointer -fsanitize=address,undefined -std=gnu++98 -DNTHREADS=1"
cp ext/cacti7-sanitized/cacti ext/exp25-run/cacti-asan
ASAN_OPTIONS=detect_leaks=0:malloc_fill_byte=0 UBSAN_OPTIONS=halt_on_error=1 \
  python3 -B tools/exp25_cacti_area.py ext/cacti7 ext/exp25-run/cacti-linux results/EXP25 \
  --verify-positional ext/exp25-run/cacti-asan
```
