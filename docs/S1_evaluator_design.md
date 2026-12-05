# Search track S1: evaluator design (draft, 2026-12-04, session 4)

Status: design note, written before any code. The S2 preregistrations will fix the budgets. The technology
envelope (`data/tech_envelope.yaml`) is being built by a research subagent; this note assumes its schema
(name, unit, low, high, typical, frontier, tag, sources).

## What a candidate is
A Python program whose `design()` returns a dict. OpenEvolve evolves the code (it can compute values, loop over
options or encode rules), but only the returned dict is scored. Two levels:

**Device level (`device`)**: a memory device the search may invent, described only by parameters that appear in the
envelope:
- cell technology (`dram_1t1c`, `gain_cell_2t0c`, `edram`, `slc_nand`, `xl_flash`), bit density (Gb/mm²) and die
  capacity (Gb);
- banks, subarray rows and columns, row size (B), tRC (ns), internal prefetch;
- interface: width (bits), rate (Gb/s per pin), protocol class (`lpddr`, `gddr`, `hbm_tsv`, `ucie_2.5d`,
  `hybrid_bond_3d`, `serdes`); energy per bit for the array and the IO separately;
- refresh interval and retention; for NAND, page size, tR, planes, read-disturb threshold and P/E endurance.

The evaluator derives everything else and does not trust candidate claims:
- die area = capacity / density + periphery + PHY (PHY area per unit and shoreline per unit from the envelope);
- peak bandwidth per die = min(interface width × rate, banks × row size / tRC × prefetch factor), so the core array
  bandwidth must keep up with the pins;
- cost = DRAM- or NAND-process wafer cost / good dies (Poisson yield on the derived area) + package, with low, mid
  and high values;
- power = (array + IO energy per bit) × bandwidth + refresh;
- lifetime for NAND tiers from the read-disturb refresh rate (Kamil's 2026-12-04 ruling: refresh rewrites consume
  P/E cycles).

**System level (`system`)**: chips (count, FLOP per byte, scale-up lanes), memory tiers (device, count per chip,
role), placement (weights, KV, hot and cold experts, attention offload tier), and the parallel layout's search
space. Built on `model/chassis.py::build` and timed with `model/gpu_step.py`, the same step model as the GPU
baseline, including MTP and the hidden-size overhead scaling (EXP03).

## Score
- Primary: the geometric mean over the *search* workloads of (chassis decode tokens/s per dollar of four-year cost)
  ÷ (HGX B300's), at matched per-user speed. Settings: the "reference" overheads (53 µs per layer at DeepSeek's
  width, 62 % memory efficiency), not the design case. The search must win under sober assumptions, or it is
  not a finding.
- OpenEvolve `combined_score` = that ratio. Every failure scores 0.0 (OpenEvolve's own failure value), and an
  admission hook keeps 0-scored programs out of the islands, as in Vidur EXP102.
- MAP-Elites feature axes (bins of 4): log capacity per chassis (TB) and log cost per unit of bandwidth
  ($ per GB/s). These keep cheap-bandwidth and big-capacity designs alive side by side. A third axis, the fraction of
  bytes on a non-DRAM tier, can be added in S2 if the first runs collapse onto DRAM-only designs.

## Guards against gaming
1. **Envelope:** any device parameter outside [low, high] scores 0. A `frontier` value is allowed only in a
   separately labelled stretch run.
2. **Hard physical limits:** die area ≤ reticle; die perimeter ≥ the summed shoreline of interfaces; power ≤ 14 kW;
   board area ≤ 10 rack units × area per unit; power density per rack unit under the air or liquid limit;
   pins and lanes per package under the envelope; core bandwidth ≥ pin bandwidth.
3. **Derived, not declared:** cost, power, area and bandwidth are computed by the evaluator from envelope
   parameters. The candidate cannot state them.
4. **Held-out set the search never sees:**
   - search workloads: DeepSeek-R1 FP4, Qwen3-235B FP8, Llama-3.3-70B FP8, at 35 tok/s per user, 8k/1k;
   - held-out workloads: Kimi K2, Qwen3.5-397B, gpt-oss-120b; speeds 20 and 75 tok/s per user; 32k context;
   - held-out prices: the low and high price vectors, plus a DRAM price shock (+50 % on DRAM $/GB, as in the 2026
     swings).
   Top designs are re-scored on all of these before S3.
5. **Static guard on the program:** no file, network or subprocess access. Size limit as Vidur (20 kB). Run in a
   fresh process with a timeout.

## Island seeds (S2)
1. HBM GPU-like (one B300-class device per chip, for calibration: should score about 1.0);
2. the LPDDR5X chassis (EXP02 best LPDDR5X design);
3. the GDDR7 chassis (EXP03 fixed design);
4. an attention-tier hybrid (weights on GDDR7, KV on LPDDR5X or CXL DRAM);
5. an HBF or SLC NAND cold-expert tier.

## Open questions, decided here so that nobody has to ask
- Where the evaluator runs: on the Mac (the analytical model takes about 0.05–0.5 s per design and layout search).
  The proposer calls `claude -p` directly (decision 2026-12-04).
- Budget per S2 run: to be preregistered; a starting point is 200 proposals and 4 islands, or about 3–4 h of
  proposer time at four parallel calls.
