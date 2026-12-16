"""EXP73 addendum 2 (preregistered 2026-12-15 23:52 PT): the shared-front-end route (EXP71 review: real PCIe root + 1/4 front-end
server, $11.3k / 460 W, no host in the box) through EXP73's 4U packaging, then lean-host B300 and EXP70 traffic multipliers.
Run: python3 -B tools/exp73_frontend_route.py  ->  results/EXP73/frontend_route.json   [model; multipliers model x sim]"""
import json, math, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp71_cxl_nmp as X
import exp73_packaging as S1
import model.packaging as PK

X.HOST["_rr"] = dict(usd=dict(low=11300, mid=11300, high=11300), w=dict(low=460, mid=460, high=460))
X.ARMS["_rr"] = dict(host="_rr", cxl=False, fabrics=("switch",))
L = json.loads((ROOT / "results/EXP69/leaders.json").read_text())
DES = {"hbm3e_torus9_330": dict(L["hbm3e_torus"], flop_per_byte=330.0), "hbm3e_mesh8_330": dict(L["hbm3e_mesh"], flop_per_byte=330.0)}


def run(arm, fe_u):
    load0 = PK.load
    def load():
        P = load0()
        P["front_end_u"] = dict(P["front_end_u"], mid=fe_u, high=fe_u, low=min(fe_u, P["front_end_u"]["low"]))
        return P
    PK.load = load
    S1.leaders = lambda: {k: (d, arm) for k, d in DES.items()}
    tmp = Path(tempfile.mkdtemp())
    S1.OUT = tmp
    try:
        S1.main()
    finally:
        PK.load = load0
    return json.loads((tmp / "stage1.json").read_text())


def gm(d):
    v = [x for x in d.values() if x]
    return math.exp(sum(math.log(x) for x in v) / len(v))


def main():
    from search import evaluator as E
    out = dict(host="_rr: BlueField-3 class root + 1/4 front-end server, $11.3k, 460 W (EXP71 review)", designs={})
    traffic = dict(no_drafts_chat=0.925, no_drafts_coding=0.964, drafts_low=0.99, drafts_high=1.03)   # EXP70 (stage 2(a) note)
    lean = dict(lean_20k=None, lean_37k=None)
    b300_c4 = 513000.0
    for arm, fe in (("as_is", 1.0), ("_rr", 0.25)):
        s = run(arm, fe)
        for k, row in s["designs"].items():
            X.patch(arm)
            E.enable_spec()
            sc = E.score(E.validate(dict(row["design"])))["combined_score"]
            E.SPEC_ALPHA = None
            c = row["cases"]["liquid|mid"]
            box = sc * c["per_four_year_usd_factor"]
            r = dict(score_10u=sc, packaging_factor=c["per_four_year_usd_factor"], height_u=c["height_u"], per_box_4u=box,
                     rack_tokens_vs_b300=c["per_rack_gm"], rack_usd_vs_b300=gm(c["per_rack_four_year_usd_vs_b300"]),
                     lean_b300={f"minus_{d}k": box * (b300_c4 - d * 1e3) / b300_c4 for d in (20, 37)},
                     traffic={t: box * f for t, f in traffic.items()})
            out["designs"][f"{k}|{arm}"] = r
            print(k, arm, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items() if not isinstance(b, dict)},
                  {t: round(v, 3) for t, v in r["traffic"].items()}, {t: round(v, 3) for t, v in r["lean_b300"].items()}, flush=True)
    X.patch("as_is")
    (ROOT / "results/EXP73/frontend_route.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
