"""EXP09 analysis: NAND-tier gain over the best DRAM-only chassis, by context, setting and D (decode tokens per KV write).
Usage: python3 -B tools/exp09_analyze.py -> results/EXP09/analysis.json and a printed table."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = ROOT / "results" / "EXP09" / "cases"


def main():
    rows = []
    for f in sorted(CASES.glob("*.json")):
        r = json.loads(f.read_text())
        bt, bp = r["best_by_tier"], r["best_by_tier_purchase"]
        none4, noneP = bt["none"]["ratio"], bp["none"]["ratio_purchase"]
        tiers = {k: dict(ratio_4yr=v["ratio"], gain_4yr=round(v["ratio"] / none4, 3),
                         ratio_purchase=bp[k]["ratio_purchase"], gain_purchase=round(bp[k]["ratio_purchase"] / noneP, 3),
                         design=v["design"], batch=v["batch"], nand_tb=v["nand_tb"], throughput=v["throughput"],
                         attn_ms=v["ms"]["attn"])
                 for k, v in bt.items() if k != "none"}
        best_k = max(tiers, key=lambda k: tiers[k]["gain_4yr"])
        rows.append(dict(isl=r["isl"], setting=r["setting"], d_tokens=r["d_tokens"], dram_only_4yr=none4,
                         dram_only_purchase=noneP, dram_only_throughput=bt["none"]["throughput"],
                         dram_only_design=bt["none"]["design"], best_tier=best_k, tiers=tiers))
    rows.sort(key=lambda r: (-r["isl"], r["setting"], r["d_tokens"]))
    # Preregistered test: 128k, reference setting, some D <= 16k with gain >= 1.15 (pays) / every D <= 16k < 1.05 (does not)
    ref = [r for r in rows if r["isl"] == 131072 and r["setting"] == "reference" and r["d_tokens"] <= 16384]
    gains = [max(t["gain_4yr"] for t in r["tiers"].values()) for r in ref]
    verdict = ("pays" if any(g >= 1.15 for g in gains) else "does not pay" if all(g < 1.05 for g in gains)
               else "conditional") if ref else "incomplete"
    out = dict(verdict=verdict, gains_128k_reference_D_le_16k=gains, rows=rows)
    (ROOT / "results" / "EXP09" / "analysis.json").write_text(json.dumps(out, indent=1))
    print("verdict:", verdict, gains)
    for r in rows:
        t = r["tiers"]
        print(f"{r['isl'] // 1024:>4}k {r['setting']:<20} D {r['d_tokens']:>6}  DRAM-only {r['dram_only_4yr']:.3f} "
              f"(purchase {r['dram_only_purchase']:.3f})  " +
              "  ".join(f"{k} {v['ratio_4yr']:.3f} x{v['gain_4yr']:.2f}" for k, v in t.items()) +
              f"  | best {r['best_tier']}: {t[r['best_tier']]['design']}, batch {t[r['best_tier']]['batch']}, "
              f"{t[r['best_tier']]['nand_tb']} TB NAND")


if __name__ == "__main__":
    main()
