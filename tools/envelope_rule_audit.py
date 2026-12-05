"""Audit search designs against the envelope's coupled rules that evaluator v4.1 does not enforce (session 10).

For each design (seeds, and every scored program of a run's latest checkpoint) it reports:
  * chip (package) power at mid and at unfavourable energy inputs, against cooled_device_power (1,000 W air ceiling,
    1,400 W liquid-cooled shipping parts);
  * die-edge use: memory + SerDes shoreline / usable perimeter (the evaluator grows the die to fit, so this is <= 1);
  * custom DRAM die: chosen die-to-die edge density against the densest interface a DRAM-process die ships with
    (HBM3E: 1,024 pins x 9.4-9.8 Gb/s over the host PHY's 5-7.5 mm of edge, hbm_phy_shoreline_mm), i.e. the envelope's
    "logic on a DRAM die pays the DRAM-process penalty" rule applied to the DRAM side of the link;
  * custom DRAM die floorplan: whether the ring-0 dies still fit when the logic die's SerDes edge is taken out of the
    ring-0 side length (v4.1 places DRAM dies on the whole logic-die perimeter).

Usage: nice python3 -B tools/envelope_rule_audit.py results/EXP14 [SEED.py ...]  -> <run>/envelope_rule_audit.json
Serial, one process.
"""
from __future__ import annotations

import glob
import json
import math
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as EV  # noqa: E402
from search import device as DV  # noqa: E402

COOLED_W = dict(air=1000.0, liquid=1400.0)          # cooled_device_power low / high
# Densest shipping DRAM-process die interface: HBM3E, 1,024 x 9.4 Gb/s (GUC PHY rating) = 9.6 Tb/s over 5-7.5 mm of
# host edge (hbm_phy_shoreline_mm low-typical) = 1.3-1.9 Tb/s/mm. [estimate from envelope entries]
DRAM_PROCESS_D2D_TBPS_PER_MM = 9.6 / 5.0


def latest_checkpoint(run: pathlib.Path) -> pathlib.Path | None:
    cks = sorted(glob.glob(str(run / "openevolve" / "checkpoints" / "checkpoint_*")), key=lambda p: int(p.rsplit("_", 1)[1]))
    return pathlib.Path(cks[-1]) if cks else None


def designs_from_run(run: pathlib.Path) -> list[tuple[str, dict, float]]:
    ck = latest_checkpoint(run)
    out = []
    if ck is None:
        return out
    for f in glob.glob(str(ck / "programs" / "*.json")):
        p = json.loads(pathlib.Path(f).read_text())
        if (p.get("metrics") or {}).get("combined_score", 0) <= 0:
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as t:
            t.write(p["code"])
        try:
            d = EV.validate(EV.load_design(t.name))
        except Exception:  # noqa: BLE001
            continue
        out.append((f"{run.name}:{p['id'][:8]}", d, p["metrics"]["combined_score"]))
    return out


def floorplan_minus_serdes(logic_mm2: float, units: int, dram_mm2: float, package: str, link_edge_mm: float,
                           serdes_mm: float) -> bool:
    """v4.1 ring placement, but ring 0 loses the SerDes edge (in whole die slots)."""
    a = math.sqrt(logic_mm2)
    for r in DV.ASPECTS:
        w, L = math.sqrt(dram_mm2 / r), math.sqrt(dram_mm2 * r)
        if w + 1e-9 < link_edge_mm:
            continue
        placed, k = 0, 0
        while placed < units:
            if DV.GAP_MM + k * (L + DV.GAP_MM) > DV.REACH_MM[package] + 1e-9:
                break
            side = a + 2 * k * (L + DV.GAP_MM)
            n = 4 * int(side // (w + DV.GAP_MM))
            if k == 0:
                n -= math.ceil(serdes_mm / (w + DV.GAP_MM))
            placed += max(n, 0)
            k += 1
        if placed >= units:
            return True
    return False


def audit(d: dict) -> dict:
    b, I = EV.build_design(d, "mid")
    if b is None:
        return dict(feasible=False)
    bh, _ = EV.build_design(d, "mid", energy_scen="high", uncapped=True)
    S = I["silicon"]
    serdes = (d["serdes_lanes"] if d["chips"] > 1 else 0) * I["fabric"]["serdes_shoreline_mm"]["mid"]
    if d["memory"] == "custom_dram":
        x = DV.memory_entry(d["device"], EV.envelope())
        mem_shore = d["units_per_chip"] * x["edge_mm"]
    else:
        mem_shore = d["units_per_chip"] * I["memory"][d["memory"]]["shoreline_mm"]["mid"]
    if d.get("second_memory"):
        s2 = d["second_memory"]
        mem_shore += s2["units_per_chip"] * I["memory"][s2["memory"]]["shoreline_mm"]["mid"]
    perim = 4 * math.sqrt(b["die_mm2"]) * S["usable_perimeter"]
    out = dict(feasible=True, chips=d["chips"], chip_w_mid=round(b["chip_w"]), chip_w_unfav=round(bh["chip_w"]),
               over_air=bh["chip_w"] > COOLED_W["air"], over_liquid=bh["chip_w"] > COOLED_W["liquid"],
               die_mm2=round(b["die_mm2"]), edge_use=round((mem_shore + serdes) / perim, 3), pad_limited=b["pad_limited"])
    if d["memory"] == "custom_dram":
        dv = d["device"]
        out.update(package=dv["package"], d2d_tbps_per_mm=dv["d2d_tbps_per_mm"],
                   d2d_above_dram_process=dv["d2d_tbps_per_mm"] > DRAM_PROCESS_D2D_TBPS_PER_MM + 1e-9,
                   floorplan_ok_minus_serdes=floorplan_minus_serdes(b["die_mm2"], d["units_per_chip"],
                                                                    x["dram_die_mm2"]["mid"], dv["package"],
                                                                    x["edge_mm"], serdes))
    return out


def main(argv: list[str]) -> None:
    run = pathlib.Path(argv[0])
    items = []
    for s in argv[1:]:
        try:
            items.append((f"seed:{pathlib.Path(s).stem}", EV.validate(EV.load_design(s)), None))
        except Exception as e:  # noqa: BLE001 - inadmissible seed (e.g. search/seeds/v3 under v4)
            print(f"skip {s}: {e}"[:160])
    items += designs_from_run(run)
    seen, rows = set(), []
    for name, d, sc in items:
        k = json.dumps(d, sort_keys=True)
        if k in seen:
            continue
        seen.add(k)
        r = dict(name=name, score=sc, family=d["memory"] + ("+" + d["second_memory"]["memory"] if d.get("second_memory") else ""),
                 **audit(d))
        rows.append(r)
        print(json.dumps(r))
    summ = dict(n=len(rows),
                over_air=sum(r.get("over_air", False) for r in rows),
                over_liquid=sum(r.get("over_liquid", False) for r in rows),
                d2d_above_dram_process=sum(r.get("d2d_above_dram_process", False) for r in rows),
                floorplan_fails_minus_serdes=sum(r.get("floorplan_ok_minus_serdes") is False for r in rows),
                max_chip_w_unfav=max((r.get("chip_w_unfav", 0) for r in rows), default=0))
    print(json.dumps(summ))
    (run / "envelope_rule_audit.json").write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
