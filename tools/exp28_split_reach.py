#!/usr/bin/env python3
"""EXP28: memory-link reach for split logic outlines (prereg experiments/EXP28_split_logic_reach.md, 5e8ed10).

Reuses EXP18's geometry functions unchanged (imported) and applies them face by face to a rectangular
outline. The square case must reproduce the archived EXP18 counts and worst centrelines first.
Rerun: python3 -B tools/exp28_split_reach.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import exp18_package_audit as A  # noqa: E402
from search import device  # noqa: E402

ARCH = json.loads((ROOT / "results/EXP18/package_audit.json").read_text())
G = ARCH["geometry"]
TAN, RAD, REACH = G["dram_tangential_mm"], G["dram_radial_mm"], G["channel_reach_mm"]
RESERVE = 2 * G["illustrative_assignment"]["north"]["serdes_reserve_mm"]
USABLE = 0.85
UNITS = 48
TYPICAL_PORT_MM = 1.92 / 0.9   # 120 GB/s each way = 1.92 Tb/s at 0.9 Tb/s/mm [model, EXP18]
LAYOUTS = {"square_648_regression": (G["logic_side_mm"], G["logic_side_mm"]),
           "1x2_468": (43.27, 21.63), "2x2_263": (32.45, 32.45), "1x4_192": (55.46, 13.86)}


def face_slots(length):
    return list(A.ring_slots(length, TAN, RAD, 2))


def face_counts(length, reserve, extra):
    """Slots within reach on one face (model_ring_counts counts ×4 for a square; divide back)."""
    c = A.model_ring_counts(face_slots(length), length, TAN, 0.0, extra, REACH)
    inner = c[0] // 4 - math.ceil(reserve / (TAN + device.GAP_MM) - 1e-9)
    return max(0, inner), c[1] // 4


def assign(W, H, port_rule, equal=False):
    faces = {"north": (W, RESERVE / 2), "south": (W, RESERVE / 2), "east": (H, 0.0), "west": (H, 0.0)}
    usable = {k: L * USABLE - r for k, (L, r) in faces.items()}
    tot = sum(usable.values())
    # ports in proportion to usable external length, largest remainder to reach 48
    raw = {k: UNITS * u / tot for k, u in usable.items()}
    ports = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - ports[k], reverse=True)[:UNITS - sum(ports.values())]:
        ports[k] += 1
    if equal:  # EXP18's rule: units // 4 on every face
        ports = {k: UNITS // 4 for k in faces}
    out = {}
    for k, (L, r) in faces.items():
        n = ports[k]
        pitch = usable[k] / n
        need = TYPICAL_PORT_MM if port_rule == "typical_density" else 2 * A.X16_WIDTH_MM
        if pitch < need - 1e-9:
            out[k] = {"ports": n, "pitch_mm": pitch, "fail": f"pitch {pitch:.2f} < {need:.2f} mm"}
            continue
        slots = face_slots(L)
        if len(slots) - (1 if r else 0) < n:
            out[k] = {"ports": n, "pitch_mm": pitch, "fail": f"{len(slots)} slots for {n} ports"}
            continue
        if math.comb(len(slots), n) > 10**6:
            out[k] = {"ports": n, "fail": "combinations cap exceeded"}
            continue
        best = A.allocate_side(slots, L, USABLE, r, n)
        if best is None:
            out[k] = {"ports": n, "pitch_mm": pitch, "fail": "allocate_side found no window"}
            continue
        out[k] = {"ports": n, "pitch_mm": pitch, "worst_centreline_mm": best[0],
                  "outer_ring_ports": sum(1 for x in best[1] if x["ring"] == 1)}
    worst = max((v.get("worst_centreline_mm", math.inf) for v in out.values()))
    return {"faces": out, "worst_centreline_mm": worst}


def ruling(worst):
    return "pass" if worst <= REACH - 1.0 else ("marginal" if worst <= REACH else "fail")


def main():
    res = {"experiment": "EXP28", "prereg_commit": "5e8ed10", "inputs": {
        "dram_tangential_mm": TAN, "dram_radial_mm": RAD, "reach_mm": REACH, "network_reserve_mm": RESERVE,
        "usable_fraction": USABLE, "typical_port_mm": TYPICAL_PORT_MM, "gap_mm": device.GAP_MM}, "layouts": {}}
    # regression: square 648 mm2 die vs archived EXP18
    L = G["logic_side_mm"]
    sq = A.model_ring_counts(face_slots(L), L, TAN, RESERVE, 0.0, REACH)
    arch = G["geometric_slot_sensitivity"][0]
    reg = assign(L, L, "x16_minimum", equal=True)
    arch_worst = max(v["worst_centreline_mm"] for v in G["illustrative_assignment"].values())
    res["regression"] = {"counts": sq, "archived_counts": [arch["inner_slots"], arch["outer_slots"]],
                         "worst": reg["worst_centreline_mm"], "archived_worst": arch_worst,
                         "pass": sq == [arch["inner_slots"], arch["outer_slots"]]
                         and abs(reg["worst_centreline_mm"] - arch_worst) < 1e-9}
    print("regression", res["regression"])
    if not res["regression"]["pass"]:
        print("REGRESSION FAILED: archived EXP18 geometry not reproduced; stopping before new layouts")
    else:
        for name, (W, H) in LAYOUTS.items():
            row = {"outline_mm": [W, H]}
            for rule in ("x16_minimum", "typical_density"):
                a = assign(W, H, rule)
                a["ruling"] = ruling(a["worst_centreline_mm"])
                row[rule] = a
            row["setback_sensitivity"] = {}
            for extra in (0.0, 0.5, 1.0, 2.0):
                inner = outer = 0
                for Lf, r in ((W, RESERVE / 2), (W, RESERVE / 2), (H, 0.0), (H, 0.0)):
                    i, o = face_counts(Lf, r, extra)
                    inner += i
                    outer += o
                row["setback_sensitivity"][str(extra)] = {"inner_slots_in_reach": inner, "outer_slots_in_reach": outer}
            res["layouts"][name] = row
            print(name, {r: (row[r]["ruling"], round(row[r]["worst_centreline_mm"], 2)) for r in ("x16_minimum", "typical_density")},
                  row["setback_sensitivity"]["0.0"],
                  {k: v.get("fail", round(v.get("worst_centreline_mm", 0), 2)) for k, v in row["typical_density"]["faces"].items()})
    out = ROOT / "results/EXP28"
    out.mkdir(exist_ok=True)
    (out / "analysis.json").write_text(json.dumps(res, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
