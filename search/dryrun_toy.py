"""S0 dry run: pinned OpenEvolve + the Claude CLI proposer on a toy evaluator, 2 islands seeded from different programs,
MAP-Elites on two features. Usage: .venv-oe/bin/python -m search.dryrun_toy OUT_DIR [ITERATIONS]"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

from search.oe_identity import check_identity

HERE = Path(__file__).resolve().parent / "toy"


def main():
    out = Path(sys.argv[1]).resolve()
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    out.mkdir(parents=True, exist_ok=True)
    (out / "identity.json").write_text(json.dumps(check_identity(), indent=1))
    os.environ["OE_RUN_DIR"] = str(out)
    os.environ["OE_DEADLINE"] = str(time.time() + 1800)
    from openevolve.config import Config
    from openevolve.controller import OpenEvolve
    from search import llm_claude
    cfg = Config()
    cfg.max_iterations, cfg.random_seed, cfg.checkpoint_interval = iters, 7, 2
    cfg.diff_based_evolution = True
    sysmsg = ("You improve a Python function design() that returns a toy memory-system design. Keep the function "
              "signature. Answer with SEARCH/REPLACE diffs only.")
    cfg.prompt.system_message = cfg.llm.system_message = sysmsg
    from openevolve.config import LLMModelConfig
    cfg.llm.models = [LLMModelConfig(name=llm_claude.MODEL, weight=1.0)]
    cfg.llm.evaluator_models = []
    for m in cfg.llm.models:
        m.init_client = llm_claude.init_claude_client
        m.system_message = sysmsg
    cfg.llm.retries = 0
    cfg.database.num_islands = 2
    cfg.database.island_initial_programs = [None, str(HERE / "seed_b.py")]
    cfg.database.validate_island_initial_programs()
    cfg.database.feature_dimensions = ["channels_bin", "chips_bin"]
    cfg.database.feature_bins = {"channels_bin": 4, "chips_bin": 4}
    cfg.database.migration_interval = 2
    cfg.evaluator.parallel_evaluations = 2
    cfg.evaluator.cascade_evaluation = False
    ctl = OpenEvolve(initial_program_path=str(HERE / "seed_a.py"), evaluation_file=str(HERE / "evaluator.py"),
                     config=cfg, output_dir=str(out / "openevolve"))
    best = asyncio.run(ctl.run(iterations=iters))
    db = ctl.database
    summ = {"best": best.metrics if best else None, "best_code": best.code if best else None,
            "islands": [len(i) for i in db.islands], "n_programs": len(db.programs),
            "scores": sorted(round(p.metrics.get("combined_score", 0), 3) for p in db.programs.values())}
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=str))
    print(json.dumps(summ, indent=1, default=str))


if __name__ == "__main__":
    main()
