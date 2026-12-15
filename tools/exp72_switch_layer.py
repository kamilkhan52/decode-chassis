"""EXP72 addendum (2026-12-15): price the second CXL switch layer that a 32-port, 256-lane switch chip needs.
Arithmetic on the stored A2-reviewed cases; see the EXP72 note's addendum for the preregistered method and rule."""
from __future__ import annotations
import json, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = ROOT / "results" / "EXP72" / "cxl_attach_review" / "cases"
OUT = ROOT / "results" / "EXP72" / "switch_layer.json"
PER_KW_4YR = 3364 + 2933            # model/split_decode.py
B300 = 425e3 + 14.0 * PER_KW_4YR     # mid B300 four-year cost (split_decode GPU_PRICE mid, GPU_KW)
GPU_PORTS, GPU_LANES = 8, 8 * 16
CHIP_PORTS, CHIP_LANES = 32, 256
MARGIN = 0.13
PRICE = dict(low=dict(usd=27.0, w=0.88, psu=0.30), mid=dict(usd=38.5, w=1.065, psu=0.45), high=dict(usd=55.0, w=1.4, psu=0.70))


def fabric(devices: int, dev_lanes: int = 4) -> dict:
    ports = devices + GPU_PORTS
    lanes = devices * dev_lanes + GPU_LANES
    if ports <= CHIP_PORTS and lanes <= CHIP_LANES:
        return dict(ports=ports, lanes=lanes, extra_T=0, extra_C=0, chips_C=1)
    leaves = math.ceil(ports / (CHIP_PORTS // 2))
    spines = math.ceil(leaves * (CHIP_PORTS // 2) / CHIP_PORTS)
    return dict(ports=ports, lanes=lanes, extra_T=2 * GPU_LANES, chips_C=leaves + spines,
                extra_C=CHIP_LANES * (leaves + spines) - lanes)


def extra_cost(lanes: int, p: dict) -> tuple:
    capex = lanes * (p["usd"] + p["w"] * p["psu"]) * (1 + MARGIN)
    kw = lanes * p["w"] / 1e3
    return capex + kw * PER_KW_4YR, kw


def main():
    out = {}
    for f in sorted(CASES.glob("*_35_*.json")):
        d = json.loads(f.read_text())
        best = d["best"]
        m = re.match(r"(\d+) chips", best["design"])
        devices = int(m.group(1))
        N = best["N"]
        fb = fabric(devices)
        ratio0 = d["ratio_tok_s"] * B300 / best["cost4_usd"]
        row = dict(N=N, devices=devices, fabric=fb, cost4_usd=best["cost4_usd"], ratio_4yr=ratio0, ratio_tok_s=d["ratio_tok_s"])
        for var in ("T", "C"):
            for s, p in PRICE.items():
                usd, kw = extra_cost(fb[f"extra_{var}"], p)
                row[f"{var}_{s}"] = d["ratio_tok_s"] * B300 / (best["cost4_usd"] + N * usd)
                row[f"{var}_{s}_extra_usd_per_box"] = usd
        out[f.stem] = row
    OUT.write_text(json.dumps(out, indent=1))
    for k, r in out.items():
        print(f"{k:42s} N{r['N']} dev{r['devices']:3d} ports{r['fabric']['ports']:3d} chipsC{r['fabric']['chips_C']} "
              f"base {r['ratio_4yr']:.3f}  T {r['T_low']:.3f}/{r['T_mid']:.3f}/{r['T_high']:.3f}  "
              f"C {r['C_low']:.3f}/{r['C_mid']:.3f}/{r['C_high']:.3f}")


if __name__ == "__main__":
    main()
