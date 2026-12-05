"""Chart and tables for the EXP07 deck slide (vault deck/slides/08g_exp07_kernels.html).
Reads results/EXP07/eta_run.log (part A, one JSON line per case) and results/EXP07/analysis.json (part B, if present).
Usage: python3 -B tools/exp07_slide.py > /tmp/exp07_fragment.html   (the prose around it is written by hand)
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "EXP07"
rows = [json.loads(x) for x in (RES / "eta_run.log").read_text().splitlines() if x.startswith("{")]
an = json.loads((RES / "analysis.json").read_text()) if (RES / "analysis.json").exists() else {}
SER = {"gpu_equal_overheads": ("GPU-equal overheads", "#257de0"), "reference": ("Reference setting", "#f47230")}

W, H, L, R, T, B = 560, 300, 56, 150, 16, 44
xmax, ymax = 0.8, 2.0
px = lambda x: L + (W - L - R) * x / xmax  # noqa: E731
py = lambda y: T + (H - T - B) * (1 - y / ymax)  # noqa: E731
svg = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="DeepSeek-R1 chassis to B300 tokens per '
       f'dollar against the chassis attention efficiency" style="font:11px system-ui,sans-serif">']
for y in (0, 0.5, 1.0, 1.5, 2.0):
    ref = y in (1.0, 1.5)
    dash = ' stroke-dasharray="4 3"' if ref else ""
    svg.append(f'<line x1="{L}" x2="{W - R}" y1="{py(y):.1f}" y2="{py(y):.1f}" stroke="{"#999" if ref else "#e6e6e6"}" '
               f'stroke-width="1"{dash}/>')
    svg.append(f'<text x="{L - 6}" y="{py(y) + 4:.1f}" text-anchor="end" fill="#555">{y:.1f}×</text>')
svg.append(f'<text x="{W - R + 4}" y="{py(1.0) + 4:.1f}" fill="#555">parity</text>')
svg.append(f'<text x="{W - R + 4}" y="{py(1.5) + 4:.1f}" fill="#555">support threshold</text>')
for x in (0, 0.2, 0.4, 0.6, 0.8):
    svg.append(f'<text x="{px(x):.1f}" y="{H - B + 16}" text-anchor="middle" fill="#555">{x:.1f}</text>')
svg.append(f'<text x="{(L + W - R) / 2}" y="{H - 8}" text-anchor="middle" fill="#333">Chassis decode-attention efficiency '
           f'(fraction of FP8 peak)</text>')
svg.append(f'<text transform="translate(14 {(T + H - B) / 2}) rotate(-90)" text-anchor="middle" fill="#333">Tokens/s per $, '
           f'chassis ÷ B300</text>')
marks = [(0.318, "model as fitted (0.32)")]
if an.get("eta_new"):
    marks.append((an["eta_new"], f"new chip, generic kernel ({an['eta_new']:.2f})"))
for i, (x, lab) in enumerate(marks):
    svg.append(f'<line x1="{px(x):.1f}" x2="{px(x):.1f}" y1="{T}" y2="{H - B}" stroke="#333" stroke-width="1" stroke-dasharray="2 3"/>')
    svg.append(f'<text x="{px(x) + 4:.1f}" y="{T + 10 + 12 * i}" fill="#333">{lab}</text>')
for s, (name, col) in SER.items():
    pts = sorted((r["eta_attn"], r["per_usd"]) for r in rows if r["setting"] == s and r["per_usd"])
    if not pts:
        continue
    svg.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" points="'
               + " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts) + '"/>')
    for x, y in pts:
        svg.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="{col}" stroke="#fff" stroke-width="2">'
                   f'<title>{name}: efficiency {x:.3g} → {y:.2f}×</title></circle>')
    x, y = pts[-1]
    svg.append(f'<text x="{px(x) + 8:.1f}" y="{py(y) + 4:.1f}" fill="#333">{name}</text>')
svg.append("</svg>")

tab = ['<table style="font-size:12px"><tr><th class=n>Attention<br>efficiency</th>'
       + "".join(f"<th class=n>{SER[s][0]}<br>per $ (throughput)</th>" for s in SER) + "<th>Best design (GPU-equal)</th></tr>"]
for e in sorted({r["eta_attn"] for r in rows}):
    cells = []
    for s in SER:
        r = next((r for r in rows if r["setting"] == s and r["eta_attn"] == e), None)
        cells.append(f"{r['per_usd']:.2f}× ({r['throughput']:.2f}×)" if r and r["per_usd"] else "")
    d = next((r["design"] for r in rows if r["setting"] == "gpu_equal_overheads" and r["eta_attn"] == e), "")
    tab.append(f"<tr><td class=n>{e:.3g}</td>" + "".join(f"<td class=n>{c}</td>" for c in cells)
               + f"<td style='font-size:11px'>{d}</td></tr>")
tab.append("</table>")

kt = []
if an.get("devices"):
    kt.append('<table style="font-size:12px"><tr><th>GPU</th><th>Fastest kernel</th><th class=n>Generic ÷ fastest,<br>chassis '
              'batches (32–64)</th><th class=n>Generic ÷ fastest,<br>B300 batches (128–256)</th><th class=n>Fastest kernel,<br>'
              'share of BF16 peak</th><th class=n>Time, 4 vs 1<br>query tokens</th></tr>')
    for d in an["devices"]:
        best = ", ".join(sorted(d["best_kernel_counts"]))
        kt.append(f"<tr><td>{d['device'].replace('NVIDIA ', '')}</td><td>{best}</td><td class=n>{d['R_chassis_cells']:.2f}</td>"
                  f"<td class=n>{d['R_gpu_cells']:.2f}</td><td class=n>{d['eta_c_best_headline']:.2f}</td>"
                  f"<td class=n>{d['draft_depth_ratio_best']:.2f} (model {d['draft_depth_ratio_model']:.2f})</td></tr>")
    kt.append("</table>")
print('<div class="cols"><div>' + "\n".join(svg) + '</div><div>' + "\n".join(kt) + "\n" + "\n".join(tab) + "</div></div>")
