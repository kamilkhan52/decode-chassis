# EXP24 — DDR5-6400 STREAM bandwidth and DRAM energy admission

Preregistered 2026-12-06 PT, Plan G3. This experiment tests whether an unmodified
device simulator can reproduce sustained DDR5 bandwidth at a known population.
The bandwidth and energy gates are independent.

## Frozen evidence and comparison

- Primary hardware: Boston Limited's single-socket EPYC 9575F with eight
  populated channels, eight 32 GB DDR5-6400 ECC RDIMMs, one DIMM per channel.
  Its STREAM Triad delivers 332.3 GB/s of program bytes. Its Intel MLC
  STREAM Triad-like and all-read measurements are 331.7 and 383.7 GB/s.
- Held-out check: Boston's single-socket Xeon 6761P with the same eight-module
  population. STREAM Triad is 326.7 GB/s, MLC Triad-like is 328.0 GB/s and
  MLC all reads are 383.2 GB/s. The host models share the same DRAM-controller
  scenario so this measures portability of the first-order device model.
  Boston's 12-DIMM AMD measurements remain a source-side population
  cross-check, since upstream CacheLineInterleave requires a power of two
  and this experiment models paired subchannels explicitly.
- Each socket's published population has 409.6 GB/s of named payload pin
  bandwidth (eight 64-bit channels at 6,400 MT/s). Model it as 16
  independently scheduled 32-bit subchannels, each issuing 64 B payload
  bursts. ECC bytes, host fabric, command-bus sharing across subchannels,
  register delay, actual host address hash and host injection are outside
  this model. Boston does not give the RDIMM part number, rank structure,
  STREAM compiler flags or bus counters.
- STREAM counts two input reads and one output write. Non-temporal
  stores imply 2:1 read/write bus traffic. A write-allocate miss adds
  one read per output, giving 3:1 bus traffic and a 3/4 conversion
  from bus bytes to STREAM bytes. Compare both policies with the
  STREAM score. The companion MLC Triad-like test explicitly uses
  two input streams and a non-temporal write and is the unambiguous
  mixed-traffic anchor.
- Primary source: [Boston Limited, test setup and STREAM/MLC tables](https://boston.co.uk/content-hub/amd-epyc-and-intel-xeon-memory-bandwidth/).
  Accounting: [STREAM benchmark author, bytes counted](https://www.cs.virginia.edu/stream/ref.html).
  MLC traffic: [Intel MLC download and bundled README, mode W10](https://www.intel.com/content/www/us/en/developer/articles/tool/intelr-memory-latency-checker.html).

## Method and gate

Use Ramulator2 v2.1.0, commit `38c51d40a976c6b07fbc09de869a7e08dc187d29`
([upstream](https://github.com/CMU-SAFARI/ramulator2/tree/38c51d40a976c6b07fbc09de869a7e08dc187d29)),
using upstream DDR5-6400AN, FRFCFS, open rows, all-bank refresh,
cache-line subchannel interleave, MOP4CLXOR address mapping, default
32-entry read/write queues and thresholds, and 2Rx8 16 Gb DRAM.
Freeze sensitivity runs changing one factor at a time: 1Rx8 32 Gb and
1Rx4 16 Gb devices, row/column mapping RoBaRaCoCh, and 64-entry queues.
The true host mapping and module geometry are unknown. Keep all outcomes.
Use line-interleaved sequential disjoint input and output arrays for the
non-temporal and read-only patterns. For the allocating case use an
additional load of each destination line and a delayed matching write
so the write buffer cannot forward future destination data to the load.

Run 4,096 cache-line groups per subchannel per stream, plus 8,192 in
the planned length sensitivity. Use 16 source ticks per memory clock
and double to 32 for an injection check on the central configuration.
Measure issued RD and WR payload commands over the middle 80% of
memory cycles, validating accepted traffic counts, channel balance
and that the observed byte mix differs from the target by at most
2 percentage points. If stream-length or injection checks change
central bandwidth by more than 3% relative, the central result
fails the convergence check.

Pass a central bandwidth anchor only if absolute relative error
is at most 15% for each measured MLC mode on both hosts. Both STREAM
store-policy predictions must be within 15% of each published STREAM
score for a store-policy-independent STREAM transfer claim. One
passing policy leaves STREAM agreement conditional. No fitting,
host efficiency multiplier, mapper selection after seeing results
or replacement of decode efficiency from this microbenchmark. A
passing result would admit only the tested bandwidth domain for
subsequent workload-specific validation. Published measurements
remain evidence even if the simulator fails.

Use DRAMPower v6.3.1, commit `1e92c59a82e5f8d4a48d9759b5427d58f44e6a15`
([upstream](https://github.com/tukl-msd/DRAMPower/tree/1e92c59a82e5f8d4a48d9759b5427d58f44e6a15)).
Run the upstream DDR5 tests and CLI fixture. Admit energy only if
a public same-part, same-scope measurement of DDR5 energy or power
exists, with rank/device count, activity, throughput, measurement
boundary, and background time matched and both idle and streaming
relative errors at most 20%. IDD table values are inputs. A
synthetic upstream fixture is a software check. Socket or wall
power alone cannot validate device energy. If the anchor is
unavailable, record the gap and keep analytic power bounds.

CPU budget at most 2 CPU-hours, no GPU. Small traces run niced
on the Mac because Cashew's shared slots are occupied. Write one
result per completed scenario, preserve both pins and commands,
and log failures. No design-space search or new search scoring.

### Execution details frozen before simulations

Central arrays use base offsets of 0, 1 GiB + 8 KiB and 2 GiB +
20 KiB. Also run an alignment sensitivity with all arrays 2 MiB
aligned, since the measurement does not report allocation alignment.
The gap between the allocating read and its write is 128 groups
per subchannel. A one-case file is considered complete only if the
input counts are exact and all subchannels issue data. The case
files separately record the observed mix validity and conservation
checks. Upstream code generation reformats the tagged C++ sources,
so the Linux build disables the Python binding build, restores the
tagged C++ files and uses a small public-API replay driver. Python
uses upstream component configs without rebuilding their wrappers.

## Result on 2026-12-06

**The DDR5 mixed-traffic anchor missed the admission limit.** The
read-only cases agree with hardware. The central mixed pattern
misses the EPYC observation by a narrow margin and the allocating
STREAM case misses both hosts by a wider margin. Keep the existing
analytic DDR5 bandwidth and power bounds for decode. The measured
host streaming rates give a hardware cross-check for eight populated
channels at this speed. They do not give end-to-end decode efficiency.

| Workload and compared byte count | EPYC GB/s [measured] | Xeon GB/s [measured] | Replay GB/s [sim] | EPYC / Xeon signed error [sim and measured] |
|---|---:|---:|---:|---:|
| MLC all reads, bus bytes | 383.7 | 383.2 | 377.4 | −1.6% / −1.5% |
| MLC Triad-like, 2:1 bus bytes | 331.7 | 328.0 | 280.9 | −15.3% / −14.4% |
| STREAM Triad, non-temporal program bytes | 332.3 | 326.7 | 280.9 | −15.5% / −14.0% |
| STREAM Triad, allocating program bytes | 332.3 | 326.7 | 247.8 | −25.4% / −24.2% |

Hardware figures come from [Boston's source tables](https://boston.co.uk/content-hub/amd-epyc-and-intel-xeon-memory-bandwidth/).
The [public copy of Intel's MLC README](https://studylib.net/doc/27955064/readme-mlc-v3.9a)
describes the two-buffer non-temporal mode. Here [measured] denotes
Boston's published benchmarks. Simulated figures and gates are in
`results/EXP24/analysis.json`. The allocating variant moves 330.4 GB/s
on the simulated bus. Its STREAM score counts only three of the four
transferred cache lines, so comparing the bus rate directly with
332.3 GB/s would give a misleading agreement [sim and measured;
allocating case JSON and STREAM reference].

### What the sensitivities show

- The longest trace and fastest injector each shift central
  bandwidth by less than 1.9%, inside the 3% check. All 24 cases
  pass the preregistered read/write mix check. In the sampled window,
  the least busy subchannel still issues at least 99.7% of the
  busiest subchannel's bursts. All original headline rates and
  counters reproduced exactly in a second full run with an additional
  diagnostic counter [sim and measured, `results/EXP24/`].
- Doubling the simulated read and write queues from 32 to 64 entries
  raises the 2:1 mixed rate from 280.9 to 338.2 GB/s (+20.4%) and cuts
  read/write changes from 30.3 to 14.6 per thousand issued data bursts.
  Pure reads barely move, from 377.4 to 378.3 GB/s. The controller uses
  fractional write watermarks, so bigger buffers also change its
  write grouping. The diagnostic identifies a plausible cause of the
  mixed discrepancy. The hosts' real queue depths and scheduling
  policies are unknown [sim, central and deeper-queues case JSONs].
- The single-rank cases give 251.3–259.4 GB/s on the same mixed trace.
  Aligning all three arrays to 2 MiB gives 266.4 GB/s. The
  column-first address mapping gives 97.9 GB/s and is a stress of
  unknown relevance to the measured hosts. These are simulation
  sensitivities, not calibrated bounds on real parts
  [sim, `results/EXP24/analysis.json` and case JSONs].
- The measured read-only tests give 93.6–93.7% of the 409.6 GB/s
  named pin peak, and the measured Triad-like tests give 80.1–81.0%
  [measured and vendor-spec arithmetic, Boston and anchor JSON].
  The read agreement supports using the published measurement as a
  device-streaming cross-check. Each decode layout still needs an
  anchor for its access pattern before a simulator result can enter
  the chassis model. There is no extrapolation to high-capacity,
  two-DIMM-per-channel, paged KV or sparse-attention hardware here.

### Energy and the next simulator

Both vendor-pinned source trees had clean tracked files after the
Linux builds. The native AppleClang build stopped on a dependent
template in Ramulator and on the `vector<bool>` iterator cast in
DRAMPower. GCC 13.3.0 in the existing Colima VM built both with no
source changes [measured, build results]. An initial DRAMPower CLI
call reported an invalid config. Repeating the upstream fixture with
explicit paths succeeded and the exit status and JSON were checked.
The full upstream CTest run passed all 369 tests. The dedicated DDR5
filter passed 56 tests. The CLI fixture contains an activate and a
precharge for a single test device. Its energy file is archived as
software evidence only [measured and sim,
`results/EXP24/drampower_fixture.json`]. The public review found
DDR5 current tables, including the device spec cited in
`data/tech_envelope.yaml`, but no matched idle and streaming rail
measurement for the benchmark setup. Keep the analytic energy range.
A next DDR5 run should log an exact DIMM part and speed, compiler and
store policy, physical read/write counters and, for energy, the
measurement boundary.

The release already contains a GDDR7-28,000 PAM3 timing model as well
as DDR5, LPDDR5 and HBM3. Reuse upstream support for a future memory
anchor. Qualifying LPDDR5X or production-rate GDDR7 requires matching
device timing, controller and measurement, and the DRAMPower release
does not implement HBM3 or GDDR7. Continue G3 with a separately
preregistered CACTI die-area anchor while those measurements are
sourced.

### Reproduce on Linux

The actual build used Ubuntu 24.04 arm64
(`ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391`),
GCC 13.3, CMake 3.28 and Python 3.12 with PyYAML. The Ramulator
configure resolved yaml-cpp to `56e3bb550c91fd7005566f19c079cb7a503223cf`
and fmt to `e69e5f977d458f2650bb346dadf2ad30c5320281`. DRAMPower
uses the dependency versions in its pinned CMake files.

```bash
cmake -S ext/ramulator2 -B ext/ramulator2/pinned-linux -G Ninja \
  -DRAMULATOR_PYTHON_BINDINGS=OFF
cmake --build ext/ramulator2/pinned-linux --parallel 3
g++ -std=c++20 -O2 -Iext/ramulator2/src -Iext/ramulator2/ext/fmt/include \
  calib/memory/exp24_replay.cpp -Lext/ramulator2 -Wl,-rpath,"$PWD/ext/ramulator2" \
  -lramulator -o ext/ramulator2/pinned-linux/exp24_replay
PYTHONPATH=ext/ramulator2/python python3 -B calib/memory/exp24_stream.py \
  --driver ext/ramulator2/pinned-linux/exp24_replay --output ext/exp24-rerun
cmake -S ext/DRAMPower -B ext/DRAMPower/linux-build -G Ninja \
  -DOPTIMIZE_FOR_NATIVE=OFF -DDRAMPOWER_BUILD_TESTS=ON -DCMAKE_BUILD_TYPE=Release
cmake --build ext/DRAMPower/linux-build --parallel 3
ctest --test-dir ext/DRAMPower/linux-build --output-on-failure
res="$PWD/ext/DRAMPower/tests/tests_drampower/resources"
ext/DRAMPower/linux-build/bin/cli -c "$res/cliconfig.json" \
  -m "$res/ddr5.json" -t "$res/ddr5.csv"
```

The code, benchmarks, stats capture and verification use CPU only.
No accelerator, cluster allocation or provider proposal was used.
