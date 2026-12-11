"""EXP43 outside check [measured]: what a shipping HBM accelerator from another vendor attains against B300.

AMD Instinct MI355X has B300's memory (288 GB HBM3E, 8 TB/s) at a lower price. From the stored InferenceX snapshot
(data/external/inferencex_2026-12-04/, DeepSeek-R1, 8k in / 1k out) take each system's measured frontier of decode
tokens/s per GPU against tokens/s per user and read it at 35 tokens/s per user (linear between the two frontier points
around 35), as the project does for B300. Prices: vault assets/prices.csv (MI355X street 25-30k USD per card, analyst).
Output: results/EXP43/outside_mi355x.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / "data/external/inferencex_2026-12-04/bench_DeepSeek-R1-0528.json").read_text())
PER_KW_4YR, KW = 6297, 14.0
B300_SERVER = dict(low=400e3, mid=425e3, high=500e3)          # as EXP41 inputs
MI355X_CARD = dict(low=25e3, mid=27.5e3, high=30e3)           # prices.csv 2026-12-11 (Silicon Analysts) [analyst estimate]


def frontier_at(hw: str, u: float = 35.0):
    pts = sorted(((r["metrics"]["median_intvty"], r["metrics"]["output_tput_per_gpu"], r) for r in D
                  if r["hardware"] == hw and (r["isl"], r["osl"]) == (8192, 1024)), key=lambda p: -p[0])
    fr, best = [], -1.0
    for p in pts:
        if p[1] > best:
            fr.append(p)
            best = p[1]
    hi = min((p for p in fr if p[0] >= u), key=lambda p: p[0])
    lo = max((p for p in fr if p[0] < u), key=lambda p: p[0])
    v = hi[1] + (hi[0] - u) / (hi[0] - lo[0]) * (lo[1] - hi[1])
    desc = lambda p: dict(tok_s_user=round(p[0], 1), tok_s_gpu=round(p[1]), framework=p[2]["framework"],
                          precision=p[2]["precision"], spec=p[2]["spec_method"], disagg=p[2]["disagg"],
                          decode_gpus=p[2]["num_decode_gpu"], date=p[2]["date"], run_url=p[2]["run_url"])
    return round(v, 1), desc(hi), desc(lo)


def main():
    out = {}
    for hw in ("b300", "mi355x"):
        v, hi, lo = frontier_at(hw)
        out[hw] = dict(tok_s_per_gpu_at_35=v, point_above=hi, point_below=lo)
    r = out["mi355x"]["tok_s_per_gpu_at_35"] / out["b300"]["tok_s_per_gpu_at_35"]
    out["mi355x_over_b300_tokens_per_gpu"] = round(r, 3)
    # Per four-year dollar [estimate]: an 8-card MI355X server priced as B300's server less its GPUs' share plus the
    # cards. B300's non-GPU share is taken from the chassis model's host, power, mechanical and margin scale: we use
    # the simpler bound of the same non-GPU cost as our chassis (about 60k USD) and the same 14 kW.
    non_gpu = 60e3
    out["per_four_year_usd"] = {}
    for k in ("low", "mid", "high"):
        srv = 8 * MI355X_CARD[k] + non_gpu
        out["per_four_year_usd"][k] = dict(server_usd=srv, ratio=round(
            r * (B300_SERVER["mid"] + KW * PER_KW_4YR) / (srv + KW * PER_KW_4YR), 3))
    (ROOT / "results/EXP43").mkdir(exist_ok=True)
    (ROOT / "results/EXP43/outside_mi355x.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
