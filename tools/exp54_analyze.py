"""EXP54 part A analysis: proxy real-traffic ratio = steady (with speculation, alpha 0.6) x the family seed's measured traffic
adjustment (EXP47 applied / steady); best per family, the preregistered qualification rule, the alpha 0.5 / 0.7 held-out check
for the top 30 (if scored), and the best design per compute-per-byte value. Output results/EXP54/partA_summary.json.
Run: python3 -B tools/exp54_analyze.py
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"


def k(d):
    return json.dumps(d, sort_keys=True)


def main():
    ap = json.loads((R / "EXP47/applied.json").read_text())["families"]
    adj = {f: {tr: ap[f][tr]["applied"] / ap[f][tr]["steady_length_matched"] for tr in ("bltraceA", "blcoder")} for f in ap}
    load = lambda a: {k(r["design"]): r for r in map(json.loads, (R / f"EXP54/rescore_a{a}.jsonl").read_text().splitlines())
                      if "error" not in r} if (R / f"EXP54/rescore_a{a}.jsonl").exists() else {}  # noqa: E731
    A = {a: load(a) for a in (0.5, 0.6, 0.7)}

    def proxy(r):
        f = r["design"]["memory"]
        return (r["bltraceA"] * adj[f]["bltraceA"], r["blcoder"] * adj[f]["blcoder"])
    rows = sorted((r for r in A[0.6].values() if r["design"]["memory"] in adj), key=lambda r: -min(proxy(r)))
    out = dict(n_scored=len(rows), adjustments=adj, best_by_family={}, best_by_flop_per_byte={}, qualified=[])
    for r in rows:
        f, fb = r["design"]["memory"], r["design"]["flop_per_byte"]
        p = proxy(r)
        out["best_by_family"].setdefault(f, dict(design=r["design"], proxy_chat=p[0], proxy_coding=p[1]))
        out["best_by_flop_per_byte"].setdefault(f"{f}|{fb}", dict(design=r["design"], proxy_chat=p[0], proxy_coding=p[1]))
        if min(p) >= 1.0:
            r7 = A[0.7].get(k(r["design"]))
            out["qualified"].append(dict(design=r["design"], a06=p, a07=proxy(r7) if r7 else None))
    out["top30"] = [dict(design=r["design"], **{f"a{a}": (proxy(A[a][k(r['design'])]) if k(r["design"]) in A[a] else None)
                                                for a in (0.5, 0.6, 0.7)}) for r in rows[:30]]
    (R / "EXP54/partA_summary.json").write_text(json.dumps(out, indent=1))
    print("scored", len(rows), "qualified", len(out["qualified"]))
    for f, v in out["best_by_family"].items():
        print(f, round(v["proxy_chat"], 3), round(v["proxy_coding"], 3), v["design"])
    for kk, v in sorted(out["best_by_flop_per_byte"].items()):
        if kk.startswith("hbm4") or kk.startswith("hbm3e"):
            print("  ", kk, round(v["proxy_chat"], 3), round(v["proxy_coding"], 3))


if __name__ == "__main__":
    main()
