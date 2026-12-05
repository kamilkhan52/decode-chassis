"""EXP01 report: measured vs modelled decode-only Pareto frontiers, and the two deck charts.

Measured decode-GPU throughput for a disaggregated row = running batch x workers / TPOT / decode GPUs, where the
running batch comes from Little's law (see calibrate_gpu.load_points). Writes results/EXP01/frontier.csv,
results/EXP01/frontier.svg and results/EXP01/scatter.svg (also copied to the vault deck assets).
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP01"
VAULT_ASSETS = pathlib.Path.home() / "hermes-memories/20_Research/Decode_Chassis/deck/assets"
CASES = [("b300", "deepseek_v3", "fp4", 8192, 1024, "HGX B300, DeepSeek-R1 FP4"),
         ("gb300", "deepseek_v3", "fp4", 8192, 1024, "GB300 NVL72, DeepSeek-R1 FP4"),
         ("h200", "deepseek_v3", "fp8", 8192, 1024, "HGX H200, DeepSeek-R1 FP8"),
         ("b200", "deepseek_v3", "fp4", 8192, 1024, "HGX B200, DeepSeek-R1 FP4")]


def pareto(points):
    pts = sorted(points, key=lambda p: -p[0])
    out, best = [], -1
    for u, g, *rest in pts:
        if g > best:
            out.append((u, g, *rest))
            best = g
    return sorted(out)


def measured_frontier(pts, hw, model, prec, isl, osl):
    sel = []
    for r in pts:
        if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == (hw, model, prec, isl, osl) and r["disagg"]:
            n_dec = r["tp"] * r["workers"]
            sel.append((1 / r["tpot"], r["batch"] * r["workers"] / r["tpot"] / n_dec, r["framework"]))
    return pareto(sel)


def svg_frontier(rows, path):
    W_, H_, L, R, T, B = 760, 430, 70, 20, 20, 60
    xs = [r["tok_s_user"] for r in rows]
    ys = [max(r["meas_tok_s_gpu"], r["model_tok_s_gpu"] or 0) for r in rows]
    xmax = max(xs) * 1.1
    ymax = 10 ** math.ceil(math.log10(max(ys)))
    ymin = 10
    X = lambda x: L + (W_ - L - R) * x / xmax
    Y = lambda y: T + (H_ - T - B) * (1 - (math.log10(max(y, ymin)) - math.log10(ymin)) / (math.log10(ymax) - math.log10(ymin)))
    colors = {"b300": "#1f5fa8", "gb300": "#2a9d8f", "h200": "#b5651d", "b200": "#7b4ea3"}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" font-family="Helvetica,Arial,sans-serif" font-size="12">',
         f'<rect width="{W_}" height="{H_}" fill="white"/>']
    e = math.log10(ymin)
    while e <= math.log10(ymax) + 1e-9:
        y = Y(10 ** e)
        s.append(f'<line x1="{L}" x2="{W_-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e5e5e5"/>'
                 f'<text x="{L-6}" y="{y+4:.1f}" text-anchor="end" fill="#555">{int(10**e):,}</text>')
        e += 1
    for xv in range(0, int(xmax) + 1, 50):
        s.append(f'<line x1="{X(xv):.1f}" x2="{X(xv):.1f}" y1="{T}" y2="{H_-B}" stroke="#f0f0f0"/>'
                 f'<text x="{X(xv):.1f}" y="{H_-B+16}" text-anchor="middle" fill="#555">{xv}</text>')
    s.append(f'<text x="{(L+W_-R)/2}" y="{H_-18}" text-anchor="middle">Per-user speed (output tokens/s per user)</text>')
    s.append(f'<text transform="translate(16,{(T+H_-B)/2}) rotate(-90)" text-anchor="middle">Decode output tokens/s per decode GPU (log)</text>')
    legend_y = T + 8
    for hw, *_rest, label in CASES:
        rr = [r for r in rows if r["hw"] == hw]
        if not rr:
            continue
        c = colors[hw]
        for r in rr:
            s.append(f'<circle cx="{X(r["tok_s_user"]):.1f}" cy="{Y(r["meas_tok_s_gpu"]):.1f}" r="4" fill="{c}"/>')
        pts = [(X(r["tok_s_user"]), Y(r["model_tok_s_gpu"])) for r in rr if r["model_tok_s_gpu"]]
        if pts:
            s.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-dasharray="6 4" points="%s"/>'
                     % (c, " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)))
        s.append(f'<circle cx="{W_-330}" cy="{legend_y}" r="4" fill="{c}"/><line x1="{W_-320}" x2="{W_-298}" '
                 f'y1="{legend_y}" y2="{legend_y}" stroke="{c}" stroke-width="2" stroke-dasharray="6 4"/>'
                 f'<text x="{W_-292}" y="{legend_y+4}">{label}</text>')
        legend_y += 18
    s.append(f'<text x="{W_-330}" y="{legend_y+8}" fill="#555">dots: measured (InferenceX); dashes: our model</text>')
    s.append("</svg>")
    path.write_text("\n".join(s))


def svg_scatter(path):
    rows = list(csv.DictReader(open(OUT / "points.csv")))
    W_, H_, L, R, T, B = 520, 430, 60, 20, 20, 55
    lo, hi = 2.0, 300.0
    P = lambda v: (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    X = lambda v: L + (W_ - L - R) * P(v)
    Y = lambda v: T + (H_ - T - B) * (1 - P(v))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" font-family="Helvetica,Arial,sans-serif" font-size="12">',
         f'<rect width="{W_}" height="{H_}" fill="white"/>']
    for v in (2, 5, 10, 20, 50, 100, 200):
        s.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H_-B}" stroke="#eee"/>'
                 f'<text x="{X(v):.1f}" y="{H_-B+15}" text-anchor="middle" fill="#555">{v}</text>'
                 f'<line x1="{L}" x2="{W_-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#eee"/>'
                 f'<text x="{L-5}" y="{Y(v)+4:.1f}" text-anchor="end" fill="#555">{v}</text>')
    s.append(f'<line x1="{X(lo)}" y1="{Y(lo)}" x2="{X(hi)}" y2="{Y(hi)}" stroke="#999" stroke-dasharray="4 3"/>')
    col = {"train": "#1f5fa8", "holdout_gb300": "#2a9d8f", "holdout_gptoss": "#d1495b", "holdout_qwen35": "#e9a23b"}
    for r in rows:
        m, p = float(r["tpot_meas_ms"]), float(r["tpot_pred_ms"])
        if lo <= m <= hi and lo <= p <= hi:
            s.append(f'<circle cx="{X(m):.1f}" cy="{Y(p):.1f}" r="2.2" fill="{col[r["set"]]}" fill-opacity="0.55"/>')
    ly = T + 10
    for k, lab in (("train", "fitted (B200, B300, GB200, H100, H200)"), ("holdout_gb300", "held out: GB300"),
                   ("holdout_gptoss", "held out: gpt-oss-120b"), ("holdout_qwen35", "held out: Qwen3.5-397B (incl. RTX PRO 6000)")):
        s.append(f'<circle cx="{L+12}" cy="{ly}" r="4" fill="{col[k]}"/><text x="{L+22}" y="{ly+4}">{lab}</text>')
        ly += 16
    s.append(f'<text x="{(L+W_-R)/2}" y="{H_-15}" text-anchor="middle">Measured time per output token (ms, log)</text>')
    s.append(f'<text transform="translate(15,{(T+H_-B)/2}) rotate(-90)" text-anchor="middle">Model (ms, log)</text>')
    s.append("</svg>")
    path.write_text("\n".join(s))


def main():
    pts = C.load_points()
    P = fitted_params()
    rows = []
    for hw, mk, prec, isl, osl, label in CASES:
        for u, g, fw in measured_frontier(pts, hw, mk, prec, isl, osl):
            b = best_at_target(hw, mk, prec, isl + osl / 2, isl + osl, 1 / u, P)
            rows.append(dict(hw=hw, model=mk, prec=prec, isl=isl, osl=osl, framework=fw, tok_s_user=round(u, 2),
                             meas_tok_s_gpu=round(g, 1), model_tok_s_gpu=round(b["tok_s_gpu"], 1) if b else None,
                             model_layout=f"tp{b['tp']} ep{b['ep']} dp={b['dpattn']}" if b else "",
                             ratio_model_over_meas=round(b["tok_s_gpu"] / g, 2) if b else None))
    with open(OUT / "frontier.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    svg_frontier(rows, OUT / "frontier.svg")
    svg_scatter(OUT / "scatter.svg")
    VAULT_ASSETS.mkdir(parents=True, exist_ok=True)
    for f in ("frontier.svg", "scatter.svg"):
        shutil.copy(OUT / f, VAULT_ASSETS / f"exp01_{f}")


if __name__ == "__main__":
    main()
