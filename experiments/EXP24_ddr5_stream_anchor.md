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
