"""Search-track runner (S1/S2): pinned OpenEvolve + the Claude CLI proposer on the real evaluator (search/evaluator.py).

Usage: .venv-oe/bin/python -m search.run_search OUT_DIR ITERATIONS [SEED ...]
  SEEDs are program files (default: search/seeds/*.py); each seeds its own island. Budgets are fixed in each run's
  preregistration (experiments/EXPnn_*.md); this script only enforces ITERATIONS and a wall-clock deadline
  (OE_HOURS, default 4). Results: OUT_DIR/summary.json, OUT_DIR/openevolve/ (checkpoints), OUT_DIR/llm_calls.jsonl.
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
lanes through switches, in the space and power of one HGX B300 server (10 rack units, 14 kW).

design() must return a dict with exactly these keys:
  memory: "gddr7" | "lpddr5x" | "ddr5_rdimm" | "socamm2"
  pin_rate_gbps: per-pin data rate inside the sourced envelope (gddr7 28-30; lpddr5x and socamm2 8.533-10.7;
                 ddr5_rdimm 4.8-8.0)
  units_per_chip: integer; x32 GDDR7 devices (max 16), x16 LPDDR5X channels (max 64), RDIMM channels (max 12) or
                  SOCAMM2 modules (max 8)
  capacity_gb_per_unit: gddr7 2/3/4/6, lpddr5x 2/4/8/16, ddr5_rdimm 16/32/64/128, socamm2 96/192/256
  flop_per_byte: FP8 FLOP/s per byte/s of the chip's memory bandwidth, 10-2000
  serdes_lanes: integer 1-64 (112G lanes per chip)
  chips: integer 1-256

The evaluator derives die area (compute, PHYs, SerDes, and die edge for every interface), cost, power, board area,
the best parallel layout and the decode step time; you cannot set them. Designs over 14 kW, over 800 mm2 of die or
over the board area of 10 rack units score 0. The score is the geometric mean, over three models, of the chassis's
decode tokens per second per dollar of four-year cost divided by HGX B300's, at 35 tokens/s per user, under the
reference overhead assumptions (53 us per layer, memory efficiency 0.62). Higher is better; 1.0 is parity with the GPU. The program must not import modules, open files
or call eval/exec. Answer with SEARCH/REPLACE diffs only."""


def main():
    out = Path(sys.argv[1]).resolve()
    iters = int(sys.argv[2])
    seeds = [str(Path(s).resolve()) for s in sys.argv[3:]] or sorted(str(p) for p in (ROOT / "search" / "seeds").glob("*.py"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "identity.json").write_text(json.dumps(check_identity(), indent=1))
    os.environ["OE_RUN_DIR"] = str(out)
    os.environ["OE_DEADLINE"] = str(time.time() + 3600 * float(os.environ.get("OE_HOURS", "4")))
    from openevolve.config import Config, LLMModelConfig
    from openevolve.controller import OpenEvolve
    from search import llm_claude
    cfg = Config()
    cfg.max_iterations, cfg.random_seed, cfg.checkpoint_interval = iters, 11, 5
    cfg.diff_based_evolution = True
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
    cfg.database.migration_interval = 5
    cfg.evaluator.parallel_evaluations = 2
    cfg.evaluator.cascade_evaluation = False
    cfg.evaluator.timeout = 600
    ctl = OpenEvolve(initial_program_path=seeds[0], evaluation_file=str(ROOT / "search" / "evaluator.py"),
                     config=cfg, output_dir=str(out / "openevolve"))
    best = asyncio.run(ctl.run(iterations=iters))
    db = ctl.database
    progs = sorted(db.programs.values(), key=lambda p: -p.metrics.get("combined_score", 0))
    summ = {"best": best.metrics if best else None, "best_code": best.code if best else None,
            "islands": [len(i) for i in db.islands], "n_programs": len(db.programs),
            "top": [{"score": p.metrics.get("combined_score"), "metrics": p.metrics, "code": p.code} for p in progs[:10]]}
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=str))
    print(json.dumps({k: summ[k] for k in ("best", "islands", "n_programs")}, indent=1, default=str))


if __name__ == "__main__":
    main()
