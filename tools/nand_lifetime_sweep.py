"""Plan 5.1 / Kamil's 2026-12-04 ruling: the largest share of a NAND tier that may be read every decode step and still last
4 or 5 years, by NAND type, at pessimistic / typical / optimistic envelope values, for decode step rates of 16-50 per second
(EXP06 headline chassis step 63 ms with MTP = 16/s; 28.6 ms per token at 35 tok/s per user = 35/s; 50/s for a fast design).
Also: the year-life when every page is read every step. Output: results/P5/nand_lifetime.json and a markdown table.
Usage: python3 -B tools/nand_lifetime_sweep.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import nand  # noqa: E402

CASES = {"pessimistic": (0, 0, 2), "typical": (1, 1, 1), "optimistic": (2, 2, 0)}   # index into (rd, pe, ppb) tuples
rows = []
for t, p in nand.TYPES.items():
    for case, (ir, ip, ib) in CASES.items():
        rd, pe, ppb = p["rd"][ir], p["pe"][ip], p["ppb"][ib]
        for sps in (16, 35, 50):
            for op in (0.28, 1.0):
                rows.append(dict(type=t, case=case, rd=rd, pe=pe, pages_per_block=ppb, steps_per_s=sps, op=op,
                                 f_max_4y=nand.max_read_fraction(4, sps, ppb, rd, pe, op),
                                 f_max_5y=nand.max_read_fraction(5, sps, ppb, rd, pe, op),
                                 life_all_read_days=nand.lifetime_years(sps, 1.0, ppb, rd, pe, op) * 365.25))
out = ROOT / "results" / "P5"
out.mkdir(parents=True, exist_ok=True)
(out / "nand_lifetime.json").write_text(json.dumps(rows, indent=1))
print("| NAND type | Envelope case | Read limit | P/E | Pages/block | Max share read per step, 5 y (16 / 35 / 50 steps/s) | Life if all read, 35 steps/s |")
print("|---|---|---|---|---|---|---|")
for t in nand.TYPES:
    for case in CASES:
        rs = [r for r in rows if r["type"] == t and r["case"] == case and r["op"] == 0.28]
        f = " / ".join(f"{r['f_max_5y']:.2g}" for r in rs)
        r35 = next(r for r in rs if r["steps_per_s"] == 35)
        print(f"| {t} | {case} | {r35['rd']:.3g} | {r35['pe']:.3g} | {r35['pages_per_block']} | {f} | {r35['life_all_read_days']:.3g} days |")
