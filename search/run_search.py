"""Search-track runner (S1/S2): pinned OpenEvolve + the Claude CLI proposer on the real evaluator (search/evaluator.py).

Usage: .venv-oe/bin/python -m search.run_search OUT_DIR ITERATIONS [SEED ...]
  SEEDs are program files (default: search/seeds/*.py); each seeds its own island. Budgets are fixed in each run's
  preregistration (experiments/EXPnn_*.md); this script only enforces ITERATIONS and a wall-clock deadline
  (OE_HOURS, default 4). Results: OUT_DIR/summary.json, OUT_DIR/final_population/, OpenEvolve checkpoints and the
  proposer log. A deadline, usage limit or STOP file ends proposal work and snapshots the accepted population.
"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

from search.oe_identity import check_identity

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = """You improve a Python program whose function design() returns a decode-only LLM inference chassis built from
contemporary parts: many identical custom chips, each wired to its own memory devices, joined by Ethernet-style SerDes
lanes, in the space and power of one HGX B300 server (10 rack units, 14 kW).

design() must return a dict with these required keys:
  memory: "gddr7" | "lpddr5x" | "ddr5_rdimm" | "socamm2" (or "hbm3e" | "hbm4" | "gddr7_fanout", described below)
  pin_rate_gbps: per-pin data rate inside the sourced envelope (gddr7 28-30, but at most 28 with 6 GB clamshell;
                 lpddr5x 8.533-10.7, but at most 9.6 with 16 GB per channel; socamm2 8.533-9.6; ddr5_rdimm 4.8-8.0)
  units_per_chip: integer; x32 GDDR7 devices (max 16), x16 LPDDR5X channels (max 64), RDIMM channels (max 12) or
                  SOCAMM2 modules (max 8)
  capacity_gb_per_unit: gddr7 2/3/4/6, lpddr5x 2/4/8/16, ddr5_rdimm 16/32/64/128, socamm2 96/192/256
  flop_per_byte: FP8 FLOP/s per byte/s of the chip's memory bandwidth, 10-2000
  serdes_lanes: integer 1-64 (112G lanes per chip)
  chips: integer 1-256
Memory behind an advanced package (evaluator v5.6; cannot be combined with second_memory):
  memory "hbm3e" or "hbm4": HBM stacks beside the logic die on a silicon interposer. units_per_chip = stacks (max 8),
    capacity_gb_per_unit 24 or 36, pin_rate_gbps exactly 8.0 (1.024 TB/s per HBM3E stack, 2.048 per HBM4 stack). Each
    stack needs 11 mm of logic-die perimeter, and stacks plus SerDes lanes (0.33 mm each) must fit 85 % of that
    perimeter together (v5.7); package area 1.2 x (logic + stacks) is priced per mm2 and limited to
    4,719 mm2; every attach risks the package (1.85 % each at mid), which scraps the die and the stacks; the stacks
    carry the chip seller's margin (mid 0.5).
  memory "gddr7_fanout": ordinary GDDR7 devices on the board whose interfaces sit on small chiplets around the compute
    die (two devices per chiplet). units_per_chip = devices (max 64), capacity_gb_per_unit 2/3/4/6, pin_rate_gbps 28.0.
    The compute die spends about 1.6 mm of edge per device instead of 4.5; each chiplet attach risks the die and the
    package; chiplet silicon and test cost 7 USD per device at mid; the GDDR7 is bought at cost.
  Optional with these three: "logic_dies": 2 splits the logic into two dies, each within 800 mm2 (10 % die-to-die area,
    die-to-die energy, per-die yield and test).
Optional fabric: "switch" (default), "torus2d", "mesh2d", or "fullmesh_groups". Direct variants wire whole
112G lanes per physical link, with the lane budget divided among a chip's maximum degree, and must pass passive
copper reach. Grid layouts must tile the fabric, and attention groups must tile each replica. Full-mesh groups
are isolated and at most 8 chips wide. Direct variants run single-stage decode under the current topology model.
Or a custom memory die: memory "custom_dram" with a "device" dict instead of pin_rate_gbps and capacity_gb_per_unit:
  device: {"package": "standard" (organic substrate, UCIe-S-class link) | "advanced" (silicon interposer, UCIe-A class),
           "die_capacity_gbit": 8-32, "bit_density_gbit_mm2": 0.17-0.565 (DRAM process; a wider datapath costs density),
           "bandwidth_per_die_gbs": up to the die's column-path limit, set by its density: 150 at <= 0.198 Gb/mm2
           (HBM-class datapath), 120 at <= 0.25 (GDDR7-class), 51.2 above (DDR5-class),
           standard package: "link_rate_gts": 16 or 24 (NRZ; no DRAM-process die has shown more); the evaluator uses
           the fewest whole UCIe-S x16 modules (1, 2 or 4; 0.5715 mm of edge and 1.54 mm deep each; payload at most
           93.75 % of raw) that carry the die's bandwidth, so 120 GB/s takes 4 modules at either rate and 90 GB/s takes
           2 at 24 GT/s;
           advanced package: "d2d_tbps_per_mm": 1.3-3.2 (the DRAM side of the link is on a DRAM process, whose
           transistors limit it to about HBM3E's 9.8 Gb/s per pin)}
  On the standard package, for rates above 120 GB/s include "column_organization": {"bank_groups": 24,
  "column_bytes": 32} or {"bank_groups": 16, "column_bytes": 64} and omit bit_density_gbit_mm2. Either expansion
  derives 0.198 Gb/mm2 and adds area and core dynamic energy. Payload is at most 150 GB/s with a 24 GT/s link.
  The proposed organizations are bounded estimates; EXP38's fixed 40-die package fails their reach check.
  logic_split (custom_dram on the standard package only; default "1x1"): "1x1" | "1x2" | "2x2" | "1x4" splits the logic
  die into that grid of chiplets, each at most 800 mm2, with 10 % of their area for die-to-die links, die-to-die energy
  for the memory traffic that crosses between chiplets, per-chiplet yield, test and attach cost; chiplets may grow up
  to 30 % (paid) to gain edge for port windows, and each DRAM die's port window must lie on one chiplet's edge.
  units_per_chip then counts DRAM dies per chip (max 64; the package area limits it further; the dies sit in rings
  around the chip within the link's reach, and the first ring cannot use the chip edge taken by SerDes lanes). The die-to-die link must
  fit on one edge of the DRAM die, and the evaluator prices the die by its area at the 2026 DRAM price per Gb with a
  custom-die premium (no discount for densities above DDR5's). The DRAM-side link circuits are built on the DRAM process
  and take 5.5x the logic-side PHY area; each die attached risks the package (0.2 % per die at mid), and outer-ring dies
  must reach the chip within the link's reach, including any sideways offset past the chip's corners. On the standard
  package every die needs its own port window on its face of the chip, within 21.42 mm of routed centreline (25 mm bump
  to bump, less a 0.5 mm lane-length margin); DRAM dies are at most 2.5:1. Link energy is charged per raw bit in both directions (idle lanes at 15 % of
  peak) plus 0.1 W standby per die, and packages above 50 x 50 mm pay a substrate premium. A standard package may be
  at most 8,100 mm2 (90 x 90 mm) with no side longer than 105 mm.
Optionally, each chip may carry a second, different commodity memory type that holds the KV cache, while the first
memory ("memory", which may be custom_dram) then holds only the weights:
  second_memory: {"memory": ..., "pin_rate_gbps": ..., "units_per_chip": ..., "capacity_gb_per_unit": ...} with the same
                 rules as above (gddr7, lpddr5x, ddr5_rdimm or socamm2; not the same type as memory)
  placement: "kv" (the whole KV cache in the second memory; default) or "latent" (DeepSeek-V3.2 only: its small index
             keys, read in full every step, stay with the weights, and the large latent rows, of which each step reads
             only the 2,048 selected tokens, go to the second memory; for the other models it acts as "kv")
  Weights must fit in the first memory and the KV cache in the second; spare capacity in the first is not used for KV.
  Weight reads and KV reads run one after the other; the serving software may instead overlap two half-batches (one
  reading weights while the other reads KV), which reads the weights twice and pays every per-layer overhead twice,
  and the evaluator picks whichever is faster. flop_per_byte then refers to the sum of both memories' bandwidths, and
  both memories' interfaces need die area and die edge.

The evaluator derives die area (compute, PHYs, SerDes, and die edge for every interface), cost, power, board area,
the best parallel layout and the decode step time; you cannot set them. Designs over 14 kW, over 800 mm2 of die or
over the board area of 10 rack units score 0, and so do designs that would exceed 14 kW if every energy input (pJ per
FLOP, pJ per bit of memory and SerDes, switch and host watts) took its unfavourable sourced value (the provisioning
rule: roughly, keep the mid-input power below about 11 kW); under the same unfavourable inputs one chip package may
draw at most 1,400 W (the most a shipping cooled device takes). The score is the geometric mean, over four workloads, of the
chassis's decode tokens per second per dollar of four-year cost divided by HGX B300's, at 35 tokens/s per user, under
the reference overhead assumptions (53 us per layer, memory efficiency 0.62): DeepSeek-R1, Qwen3-235B and
Llama-3.1-70B at 8k input context, and DeepSeek-V3.2 (sparse attention) at 128k input context, where capacity for
the KV cache matters. At 8k context the score charges real traffic: when attention runs data-parallel in groups of
chips, every step waits for the group holding the longest requests (sampled from production traces), so few sequences
per group cost throughput, and layouts with fewer than 20 sequences per attention group are not used; tensor-parallel
attention has no groups. The best designs are also replayed on the production traces in a serving simulator. Higher is better; 1.0 is parity with the GPU. The program must not import modules, open files
or call eval/exec. Answer with SEARCH/REPLACE diffs only."""


async def run_until_budget(ctl, iterations, stop_reason):
    from openevolve import EvolutionFailedError

    evolution = asyncio.create_task(ctl.run(iterations=iterations))
    reason = None
    while not evolution.done():
        await asyncio.wait([evolution], timeout=0.05)
        reason = reason or stop_reason()
        if reason and not evolution.done():
            # Give the proposer time to cancel and reap its CLI child before
            # OpenEvolve terminates the evaluation pool.
            await asyncio.wait([evolution], timeout=0.5)
            parallel = ctl.parallel_controller
            if parallel is not None and not evolution.done():
                parallel.request_shutdown()
                break
    try:
        best = await evolution
    except EvolutionFailedError:
        reason = reason or stop_reason()
        if reason is None:
            raise
        best = ctl.database.get_best_program()
    return best, reason or "iteration budget"


def main():
    out = Path(sys.argv[1]).resolve()
    iters = int(sys.argv[2])
    seeds = [str(Path(s).resolve()) for s in sys.argv[3:]] or sorted(str(p) for p in (ROOT / "search" / "seeds").glob("*.py"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "identity.json").write_text(json.dumps(check_identity(), indent=1))
    # Record the run's settings, so a launch that lost its environment is visible at once (EXP69, first launch).
    (out / "settings.json").write_text(json.dumps({k: os.environ.get(k) for k in (
        "OE_HOURS", "OE_MIGRATION", "DC_OBJECTIVE", "OE_SYSTEM_EXTRA", "OE_FEATURES", "OE_ALLOW_CODEX")}, indent=1))
    os.environ["OE_RUN_DIR"] = str(out)
    os.environ["OE_DEADLINE"] = str(time.time() + 3600 * float(os.environ.get("OE_HOURS", "4")))
    from openevolve.config import Config, LLMModelConfig
    from openevolve.controller import OpenEvolve
    from search import llm_claude
    cfg = Config()
    cfg.max_iterations, cfg.random_seed, cfg.checkpoint_interval = iters, 11, 5
    cfg.diff_based_evolution = True
    global SYSTEM
    extra = os.environ.get("OE_SYSTEM_EXTRA")          # EXP69: a run-specific paragraph (objective, what is known)
    if extra:
        SYSTEM = SYSTEM + "\n\n" + Path(extra).read_text().strip()
    cfg.prompt.system_message = cfg.llm.system_message = SYSTEM
    cfg.llm.models = [LLMModelConfig(name=llm_claude.MODEL, weight=1.0)]
    cfg.llm.evaluator_models = []
    for m in cfg.llm.models:
        m.init_client = llm_claude.init_claude_client
        m.system_message = SYSTEM
    cfg.llm.retries = 0
    cfg.database.num_islands = len(seeds)
    cfg.database.island_initial_programs = [None] + seeds[1:]
    cfg.database.validate_island_initial_programs()
    cfg.database.feature_dimensions = ["capacity_bin", "cost_bw_bin"]
    cfg.database.feature_bins = {"capacity_bin": 4, "cost_bw_bin": 4}
    if os.environ.get("OE_FEATURES"):                  # EXP69: "name:bins,name:bins"
        fb = {k: int(v) for k, v in (x.split(":") for x in os.environ["OE_FEATURES"].split(","))}
        cfg.database.feature_dimensions, cfg.database.feature_bins = list(fb), fb
    cfg.database.migration_interval = int(os.environ.get("OE_MIGRATION", "5"))   # EXP10: 25 (EXP05 collapsed at 5)
    cfg.evaluator.parallel_evaluations = 2
    cfg.evaluator.cascade_evaluation = False
    cfg.evaluator.timeout = 600
    ctl = OpenEvolve(initial_program_path=seeds[0], evaluation_file=str(ROOT / "search" / "evaluator.py"),
                     config=cfg, output_dir=str(out / "openevolve"))
    best, reason = asyncio.run(run_until_budget(ctl, iters, lambda: llm_claude.stop_reason(out)))
    db = ctl.database
    db.save(str(out / "final_population"))
    progs = sorted(db.programs.values(), key=lambda p: -p.metrics.get("combined_score", 0))
    summ = {"best": best.metrics if best else None, "best_code": best.code if best else None,
            "islands": [len(i) for i in db.islands], "n_programs": len(db.programs), "stop_reason": reason,
            "top": [{"score": p.metrics.get("combined_score"), "metrics": p.metrics, "code": p.code} for p in progs[:10]]}
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=str))
    print(json.dumps({k: summ[k] for k in ("best", "islands", "n_programs", "stop_reason")}, indent=1, default=str))


if __name__ == "__main__":
    main()
