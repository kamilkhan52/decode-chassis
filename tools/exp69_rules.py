"""EXP69: tool-level corrections and additions to evaluator v5.7's in-package rules (search/evaluator.py is not edited
while the search runs).

1. Joint perimeter rule, corrected. `_in_package` computes the logic outline's perimeter (with the two-die ratio 1.0607 and
   the die-to-die area) and multiplies it by I["silicon"]["usable_perimeter"]; for two logic dies `build_design` has already
   multiplied that entry by the same ratio and sqrt(1 + f) (it needs that for the square-die pad rule in model/chassis.py),
   so the usable share becomes 0.9456 instead of 0.85 and the two-die gain is counted twice (limit 119.3 mm instead of
   107.2 mm for the 8-stack HBM3E leader, which needs 109.1 mm). Here: stacks + SerDes lanes + any extra interface edge
   <= 0.85 x the outline perimeter.
2. Extra interface edge: a second memory's PHYs or NAND channels on the same logic die count in that rule (stage-2 gate).
3. A NAND tier or a second memory beside in-package memory (refused by `validate`; allowed here for the gate only).
4. "Use the pool or ignore it" per workload: the second memory or tier is always paid for; each workload takes the better.

install() patches search.evaluator in this process and returns a function that restores it.
"""
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.chassis as Ch  # noqa: E402
from search import evaluator as E  # noqa: E402
from search.device import D2D_AREA_FRAC, split_perimeter_ratio  # noqa: E402

USABLE = Ch.load_inputs(3)["silicon"]["usable_perimeter"]        # 0.85, before any two-die scaling
STATE = dict(nand=None, optional_pool=False)


def extra_edge_mm(d: dict, I: dict, scen: str) -> float:
    e = 0.0
    if d.get("second_memory"):
        s2 = d["second_memory"]
        e += s2["units_per_chip"] * Ch._pick(I["memory"][s2["memory"]]["shoreline_mm"], scen)
    if STATE["nand"]:
        from model import nand_tier as NT
        kind, ch, dies = STATE["nand"][:3]
        e += NT.cost_power_area(NT.tier(kind, ch, dies, scen), scen)["shore_mm"]
    return e


def perimeter_need_limit(b0: dict, d: dict, I: dict, scen: str):
    pk = I["memory"][d["memory"]]["package"]
    k = d.get("logic_dies", 1)
    f = D2D_AREA_FRAC[scen] if k > 1 else 0.0
    per = 4 * math.sqrt(b0["die_mm2"] * (1 + f)) * (split_perimeter_ratio("1x2") if k > 1 else 1.0)
    lanes = d["serdes_lanes"] if d["chips"] > 1 else 0
    need = (d["units_per_chip"] * pk.get("adjacent_mm_per_unit", 0.0)
            + lanes * Ch._pick(I["fabric"]["serdes_shoreline_mm"], scen) + extra_edge_mm(d, I, scen))
    return need, per * USABLE


def install(fix_perimeter: bool = True):
    orig_in, orig_build, orig_ratio = E._in_package, Ch.build, E._ratio

    def in_package(b0, D, d, I, scen, ps):
        b = orig_in(b0, D, d, I, scen, ps)
        if b is None or not fix_perimeter:
            return b
        if not I["memory"][d["memory"]]["package"].get("adjacent_mm_per_unit"):
            return b
        need, limit = perimeter_need_limit(b0, d, I, scen)
        if need > limit:
            return None
        b["perimeter_need_mm"], b["perimeter_limit_mm"] = need, limit
        return b

    def build(D, scen="mid", I=Ch.INPUTS, **kw):
        if STATE["nand"] and D.nand is None:
            D = replace(D, nand=tuple(STATE["nand"]))
        return orig_build(D, scen, I, **kw)

    def ratio(b, model, prec, u, P, scen, isl=E.ISL, **kw):
        r, ev = orig_ratio(b, model, prec, u, P, scen, isl, **kw)
        dev = b["device"]
        if STATE["optional_pool"] and (dev.get("pool2") or dev.get("kv_tier")):
            plain = {**b, "device": {k: v for k, v in dev.items() if k not in ("pool2", "kv_tier")}}
            r0, ev0 = orig_ratio(plain, model, prec, u, P, scen, isl, **kw)
            if r0 > r:
                return r0, (dict(ev0, pool_used=False) if ev0 else ev0)
            return r, (dict(ev, pool_used=True) if ev else ev)
        return r, ev

    E._in_package, Ch.build, E._ratio = in_package, build, ratio

    def restore():
        E._in_package, Ch.build, E._ratio = orig_in, orig_build, orig_ratio
        STATE.update(nand=None, optional_pool=False)
    return restore
