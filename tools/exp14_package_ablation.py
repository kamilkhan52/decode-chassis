"""Reproduce which package checks reject the as-run EXP14 leader."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from search import device, evaluator  # noqa: E402


def main():
    # This evaluator revision had the edge reservation but still measured radial reach.
    old_revision = "b045e19"
    old_device = ModuleType("radial_floorplan")
    source = subprocess.check_output(["git", "show", f"{old_revision}:search/device.py"], cwd=ROOT, text=True)
    exec(compile(source, f"{old_revision}:search/device.py", "exec"), old_device.__dict__)
    run = ROOT / "results" / "EXP14"
    analysis = json.loads((run / "analysis.json").read_text())
    winner = next(row for row in analysis["rows"] if row["kind"] == "top")
    design = winner["design"]
    memory = device.memory_entry(design["device"], evaluator.envelope())
    logic_mm2 = winner["cost"]["die_mm2"]  # The PHY change affects the DRAM side only.
    old_dram_mm2 = old_device.memory_entry(design["device"], evaluator.envelope())["dram_die_mm2"]["mid"]
    new_dram_mm2 = memory["dram_die_mm2"]["mid"]
    _, inputs = evaluator.build_design(design)
    reserved_mm = evaluator._reserved_edge(design, inputs, "mid")
    package = design["device"]["package"]
    assembled_area_limit = memory["package_area_limit"]
    rows = []
    for lateral, dram_phy, reserved in itertools.product((False, True), repeat=3):
        floorplan = device.floorplan if lateral else old_device.floorplan
        dram_mm2 = new_dram_mm2 if dram_phy else old_dram_mm2
        edge_mm = reserved_mm if reserved else 0.0
        placements = {}
        for count in range(1, memory["memory"]["max_units_per_chip"] + 1):
            layout = floorplan(logic_mm2, count, dram_mm2, package, memory["edge_mm"], edge_mm)
            if layout["ok"] and max(layout["area_mm2"], 1.2 * (logic_mm2 + count * dram_mm2)) <= assembled_area_limit:
                placements[count] = layout
        requested = design["units_per_chip"]
        rows.append(dict(lateral_reach=lateral, dram_process_phy_area=dram_phy, reserve_serdes_edge=reserved,
                         largest_passing_die_count=max(placements, default=0), requested_dies_fit=requested in placements,
                         requested_layout=placements.get(requested)))
    out = dict(logic_mm2=logic_mm2, old_dram_mm2=old_dram_mm2, new_dram_mm2=new_dram_mm2,
               serdes_edge_mm=reserved_mm, requested_dies=design["units_per_chip"],
               package_area_limit_mm2=assembled_area_limit, radial_source=old_revision, rows=rows)
    (run / "package_ablation.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
