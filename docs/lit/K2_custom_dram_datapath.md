# Custom DRAM bandwidth, area and power anchors

Public source checks, 2026-12-06. Experiment and fixed variants in
[`EXP38_custom_dram_datapath.md`](../../experiments/EXP38_custom_dram_datapath.md).
A bank group shares part of its column circuitry. A column issue selects bytes
from an open row for delivery into that circuitry. Activation, the long gap
between issues to the same group, and the final off-die link bound delivery
independently. Perfect interleaving is an upper bound on the core path.
It assumes the groups' paths and downstream arbitration can carry the sum.

| Anchor | Public observation | Use in the model |
|---|---|---|
| DDR5 | Micron's public 16 Gb Rev. D data sheet specifies 8 groups of 4 banks on x4/x8 and 4 groups of 4 banks on x16, with 16n prefetch [vendor spec, data sheet]. The two configurations x8 and x16 both yield 25.6 GB/s under ideal interleaving and a 5 ns same-group gap [model]. | Eight-group blocks and the slower timing check. The legacy flat-die DDR5-like ceiling of 51.2 GB/s assumes the eight-group count with a 32 B path. That combination is hypothetical. |
| GDDR7 | Micron's product brief lists four channels across x32 and 32 B per channel access. The 32 Gb/s bin reaches a 128 GB/s I/O peak [vendor spec, table on p. 2]. The fixed EXP35 chassis uses 30 Gb/s × 32 ÷ 8 = 120 GB/s per memory position [model]. | 32 B access, 120 GB/s baseline class, and the prior 0.25 Gb/mm² GDDR7-like density estimate. That density comes from the wafer-use inference already recorded in the envelope and includes possible yield and test effects. |
| LPDDR6 | Samsung's ISSCC part has two 12-DQ subchannels at 12.8 Gb/s/pin [paper, 15.8], giving 38.4 GB/s raw before metadata/protection [model]. SK hynix demonstrated 14.4 Gb/s/pin on a 16 Gb part [paper, 15.7]. | Supports widening the bus with separable subchannels. Pin-rate and energy-efficiency figures apply to the whole device/link and do not calibrate the custom core or a DRAM-process UCIe PHY. |
| HBM3E | Micron ships an eight-high, 24 GB stack rated above 1.2 TB/s [vendor spec]. At 1.2 TB/s, an equal stack share is 150 GB/s per core die [model]. The prior envelope transcribes the 24 Gb, 11 × 11 mm Samsung HBM3E core from its HBM4 paper appendix, giving 0.198 Gb/mm² [paper, archived extraction]. | Use 150 GB/s as a conservative payload-class cap for either expansion. The equal stack share is only a normalization. The density includes TSVs, redundancy and on-die interface area and uses a different process, so it cannot isolate the cost of one organization change on a flat die. |
| HBM4 | Samsung reports 3.3 TB/s across 12 stacked core dies and a 4 nm base die [paper, ISSCC 15.6]. The equal-share arithmetic gives 275 GB/s. Its reported 24 Gb core outline of 12.8 × 11 mm gives 0.170 Gb/mm² [paper, archived appendix extraction]. | A stacked comparison and the existing lower density bound. The EXP38 flat-die link law and 150 GB/s class cap still apply. |
| Fine-Grained DRAM | O'Connor et al. use a 4 ns long gap and 32 B access in the HBM2 example (Fig. 4). Quadrupling mat wiring bandwidth in one modeled approach increases **mat** area by 77% (Fig. 3 and §2.2), and their average HBM2 datapath switching estimate is 2.24 pJ/bit (§2) [paper]. | Sign and scale checks only. The mat result does not determine whole-die area. The 4 ns value is an optimistic core timing assumption, and the study estimated energy from a floorplan and circuit model. |

## Coupling and limits

- [model] Let `G` be bank groups, `W` bytes per group per issue and `t` the same-group issue interval in ns.
  The analytic column ceiling is `G × W / t` GB/s. Keep the envelope's activation ceiling, the product-class
  ceiling and the existing whole-module UCIe-S payload check. The reference of 16 groups × 32 B at 4 ns has a
  raw core ceiling of 128 GB/s. Extra groups (24 × 32 B) and a ganged column path (16 × 64 B) give
  192 and 256 GB/s at 4 ns, or 153.6 and 204.8 GB/s at 5 ns. The expanded class is limited to
  150 GB/s before any tighter link limit. The reference would give 102.4 GB/s at 5 ns. The fast
  baseline inherits EXP35's 120 GB/s and therefore relies on faster column service than that slower case.
- [estimate] The explored partitioning is analogous to replication of known structures but assumes enough
  independent column buses and command issue slots. The path-width option gangs two 32 B paths in parallel.
  Streaming assumes enough queued reads and enough useful bytes per wide issue. Real bank conflicts, timing,
  internal interleaving, refresh, activation and controller queueing could lower usable bandwidth.
- [model, estimate] The core area per Gb goes from `1/0.25` mm² per Gb to `1/0.198` for either expansion.
  Each paid expansion adds the full difference, 26.3% of reference core area. The two paths cannot currently
  be distinguished by measured dedicated periphery areas, so the same conservative proxy is applied to both.
  Combining both expansions would give 0.164 Gb/mm² and fail the envelope's 0.17 Gb/mm² density floor.
  The final area adds the unchanged UCIe PHY macro, and the normal price/geometry path consumes that area.
  Applying a full HBM-core density proxy and charging the new PHY separately may overstate a flat die's area.
- [estimate] Incremental datapath cost is 0/0.25/0.60 pJ per useful bit per expansion. The high increment takes the
  spread between the envelope's existing 2.5 and 3.1 pJ/bit. There is no matched measurement of the incremental
  cost of duplicating these paths. Energy per bit need not rise for a superior circuit layout. The zero-increment
  diagnostic still charges activation, link power and the logic chiplets' on-package traffic.
- [model] Legacy device records can still be rescored with `validate` and `score`. The OpenEvolve entry point requires
  the explicit priced organization above 120 GB/s on organic substrate so a candidate cannot omit the new cost.
  The older interposer options remain governed by their own rules. No new OpenEvolve run was made.

## Sources

- [Micron 16 Gb DDR5 Rev. D data sheet](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7969/16gb-ddr5-sdram-dierevd.pdf).
  Group and prefetch values come from the earlier recorded full-text extraction in `data/tech_envelope.yaml`.
- [Micron GDDR7 product brief, p. 2](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3A087330f6-6d71-4575-b622-cb10f20cdaf0/original/as/gddr7-product-brief.pdf#page=2).
- [Samsung LPDDR6 author abstract, ISSCC 15.8](https://pure.skku.edu/en/publications/a-16gb-128gbs-lpddr6-sdram-with-12-dqsub-channel-wide-nrz-signali/).
- [ISSCC 2026 program, papers 15.6 to 15.9](https://submissions.mirasmart.com/ISSCC2026/PDF/ISSCC2026AdvanceProgram.pdf#page=43).
- [Micron HBM3E volume-production release](https://investors.micron.com/news/press-release/2024/Micron-Commences-Volume-Production-of-Industry-Leading-HBM3E-Solution-to-Accelerate-the-Growth-of-AI-02-26-2024/default.aspx).
- [Samsung HBM4 paper, ISSCC 15.6](https://doi.org/10.1109/ISSCC49663.2026.11409139).
  Use the primary program for stack throughput and the [author-permitted appendix transcription](https://www.vlsi.kr/en/paper-deepdive-hbm4-samsung-en/)
  for the previously sourced core outlines. IEEE blocked direct full-text verification in this session.
- [O'Connor et al., Fine-Grained DRAM, MICRO 2017](https://www.cs.utexas.edu/~skeckler/pubs/MICRO_2017_Fine_Grained_DRAM.pdf).
