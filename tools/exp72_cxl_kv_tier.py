"""EXP72 (preregistered 2026-12-15 03:20 PT, experiments/EXP72_cxl_kv_tier_beside_b300.md): CPU-less CXL near-memory box as a
KV / attention tier beside one HGX B300. Reuses tools/run_exp21.py (designs, case logic) with per-arm inputs.

Run:  nice python3 -B tools/exp72_cxl_kv_tier.py [--workers 3] [arm ...]   -> results/EXP72/<arm>/cases/*.json (resumable)
      python3 -B tools/exp72_cxl_kv_tier.py --analyze                       -> results/EXP72/analysis.json
"""
from __future__ import annotations

import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP72"
ARMS = ("exp21_now", "cpuless_cxl_box", "cxl_attach", "cxl_attach_review")
SETTINGS = ("central", "favourable", "adversarial", "central_neteq")
U = 35
# A2 GPU<->box link: PCIe 6 x16 per GPU into the box's CXL switch (one extra x16 port each end at the arm's lane price).
A2 = dict(nic_bw=8 * 16 * 7.56e9,
          lat=dict(central=2e-6, favourable=1e-6, adversarial=5e-6, central_neteq=2e-6),
          link_usd=dict(central=544.0, favourable=288.0, adversarial=1056.0, central_neteq=544.0),
          link_w=dict(central=12.0, favourable=6.0, adversarial=20.0, central_neteq=12.0))


def setup(arm: str):
    """Patch inputs and split-decode settings for this arm (per process)."""
    import model.split_decode as SD
    import run_exp21 as R
    R.OUT = OUT / arm
    if arm != "exp21_now":
        import exp71_cxl_nmp as E71
        if arm == "cxl_attach_review":
            # Post hoc sensitivity after the EXP71 fresh review (results/EXP71/review_2026-12-15.md, changes 1 and 5): a real
            # PCIe root in the box (self-hosted BlueField-3 class, $6.3k / 160 W) + 1/4 front-end server; PCIe 6 switch $22.5
            # per lane + $6 cable + one retimer ($10, 0.69 W per lane); 70 % link attainment; GPU-link latency x2.
            E71.HOST["cpuless"] = dict(usd=dict(low=8800, mid=11300, high=26300), w=dict(low=310, mid=460, high=1360))
            E71.CXL = dict(lane_gbs=7.56 * 0.7, usd=dict(low=27.0, mid=38.5, high=55.0), w=dict(low=0.88, mid=1.065, high=1.4))
        E71.patch("cpuless_cxl")
        for k in SETTINGS:
            SD.SETTINGS[k] = replace(SD.SETTINGS[k], lane_bps=7.56e9)
    if arm == "cxl_attach":
        for k in SETTINGS:
            SD.SETTINGS[k] = replace(SD.SETTINGS[k], nic_bw=A2["nic_bw"], lat=A2["lat"][k], link_usd=A2["link_usd"][k],
                                     link_w=A2["link_w"][k])
    if arm == "cxl_attach_review":
        for k in SETTINGS:
            eta = 0.7 if k != "central_neteq" else SD.SETTINGS[k].eta_net
            SD.SETTINGS[k] = replace(SD.SETTINGS[k], lane_bps=7.56e9 * 0.7, nic_bw=A2["nic_bw"], lat=2 * A2["lat"][k],
                                     eta_net=eta, link_usd=A2["link_usd"][k] / 17 * 38.5, link_w=A2["link_w"][k] / 0.375 * 1.065)


def _init(arm):
    setup(arm)
    import run_exp21 as R
    R._init()


def _case(args):
    import run_exp21 as R
    return R.case(args)


def run(arm: str, workers: int):
    import run_exp21 as R
    setup(arm)
    (OUT / arm).mkdir(parents=True, exist_ok=True)
    # Adversarial calibration on today's code, shared by all arms (GPU side only).
    cal = OUT / "adversarial_eta.json"
    if not cal.exists():
        R.OUT = OUT
        R.calibrate_adversarial()
    import shutil
    if not (OUT / arm / "adversarial_eta.json").exists():
        shutil.copy(cal, OUT / arm / "adversarial_eta.json")
    R.OUT = OUT / arm
    jobs = [(mk, prec, isl, U, s) for mk, prec, isl in R.WORKLOADS for s in SETTINGS]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(arm,)) as ex:
        for r in ex.map(_case, jobs, chunksize=4):
            print(arm, r["model"], r["isl"], r["setting"], r["ratio_4yr"] and round(r["ratio_4yr"], 3), r["by_mem"], flush=True)


def analyze():
    out = {}
    for arm in ARMS:
        for f in sorted((OUT / arm / "cases").glob("*.json")):
            r = json.loads(f.read_text())
            b = r["best"] or {}
            out.setdefault(arm, {}).setdefault(f"{r['model']}_{r['isl'] // 1024}k", {})[r["setting"]] = dict(
                ratio_4yr=r["ratio_4yr"], ratio_kw=r["ratio_kw"], ratio_tok_s=r["ratio_tok_s"], by_mem=r["by_mem"],
                N=b.get("N"), mode=b.get("mode"), design=b.get("design"), net_ms=b.get("net_ms"), gpu_ms=b.get("gpu_ms"),
                chassis_ms=b.get("chassis_ms"), cap_limited=b.get("cap_limited"), b300_kv_limited=r["b300"]["kv_limited"])
    rule = {}
    for arm in ("cpuless_cxl_box", "cxl_attach", "cxl_attach_review"):
        for wl, s in out.get(arm, {}).items():
            c, n = s.get("central", {}).get("ratio_4yr") or 0, s.get("central_neteq", {}).get("ratio_4yr") or 0
            rule[f"{arm}|{wl}"] = dict(central=c, neteq=n, supports=c >= 1.10 and n >= 1.0, neteq_ge1=n >= 1.0)
    verdict = ("supports" if any(v["supports"] for v in rule.values()) else
               "refutes" if not any(v["neteq_ge1"] for v in rule.values()) else "in between")
    res = dict(arms=out, rule=rule, verdict=verdict)
    (OUT / "analysis.json").write_text(json.dumps(res, indent=1, default=str))
    for arm, d in out.items():
        for wl, s in d.items():
            print(f"{arm:16s} {wl:18s}", {k: (round(v['ratio_4yr'], 3) if v['ratio_4yr'] else None) for k, v in s.items()},
                  "lpddr5x c:", s.get("central", {}).get("by_mem", {}).get("lpddr5x"))
    print("verdict:", verdict)


if __name__ == "__main__":
    if "--analyze" in sys.argv:
        analyze()
        sys.exit()
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
    arms = [a for a in sys.argv[1:] if a in ARMS] or list(ARMS)
    for a in arms:
        run(a, w)
    analyze()
