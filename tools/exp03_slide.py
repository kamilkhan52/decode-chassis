"""Build the EXP03 deck slide (vault deck/slides/08e_exp03.html) from results/EXP03/analysis.csv, fixed_vs_best.csv and
the EXP02 analysis (for the no-MTP comparison). Narrative text comes from results/EXP03/slide_text.json
(title, lead, meaning), written after reading the results."""
from __future__ import annotations

import csv
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
R3 = ROOT / "results" / "EXP03"
SLIDE = pathlib.Path.home() / "hermes-memories/20_Research/Decode_Chassis/deck/slides/08e_exp03.html"
NAMES = {"deepseek_v3": "DeepSeek-R1 (FP4)", "kimi_k2": "Kimi K2 (INT4)", "qwen3_235b": "Qwen3-235B (FP8)",
         "gpt_oss_120b": "gpt-oss-120b (MXFP4)", "llama31_70b": "Llama-3.3-70B (FP8)", "qwen35_397b": "Qwen3.5-397B (FP4)"}
SPEEDS = [20, 35, 50, 75, 100]
LINES = [("optimistic_overheads", "optimistic overheads", "var(--blue)", 0.4, ""),
         ("base", "design case (20 µs per layer)", "var(--blue)", 1.0, ""),
         ("gpu_equal_overheads", "GPU-equal overheads (53 µs)", "var(--blue)", 1.0, "6 4"),
         ("reference", "reference (53 µs, 62 % efficiency)", "var(--ink)", 1.0, ""),
         ("as_measured_rtx_pro", "as measured on RTX PRO 6000", "var(--orange)", 1.0, "")]


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


PARITY_DASH = ' stroke-dasharray="1 5" stroke-linecap="round"'


def dash(da):
    return f' stroke-dasharray="{da}"' if da else ""


def load(p):
    return {(r["model"], int(r["tok_s_user"]), r["setting"]): r for r in csv.DictReader(open(p))}


def chart(A, A2):
    W, H, L, Rr, T, B = 1000, 360, 80, 300, 20, 50
    lo, hi = 0.05, 5.0
    X = lambda u: L + (W - L - Rr) * (u - 20) / 80
    Y = lambda v: T + (H - T - B) * (1 - (math.log10(min(max(v, lo), hi)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="DeepSeek-R1: chassis '
         f'tokens per dollar divided by HGX B300 tokens per dollar against tokens per second per user, with speculative decoding on both sides">',
         f'<rect width="{W}" height="{H}" fill="var(--card)"/>']
    for v in (0.05, 0.1, 0.2, 0.5, 1, 2, 5):
        s.append(f'<line x1="{L}" x2="{W-Rr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"var(--mute)" if v == 1 else "var(--line)"}" '
                 f'stroke-width="{3 if v == 1 else 1}"{PARITY_DASH if v == 1 else ""}/><text x="{L-8}" y="{Y(v)+5:.1f}" text-anchor="end" font-size="14" fill="var(--mute)">{v:g}×</text>')
    for u in SPEEDS:
        s.append(f'<text x="{X(u):.1f}" y="{H-B+20}" text-anchor="middle" font-size="14" fill="var(--mute)">{u}</text>')
    s.append(f'<text x="{(L+W-Rr)/2:.0f}" y="{H-8}" text-anchor="middle" font-size="14" fill="var(--mute)">per-user speed (output tokens/s per user)</text>')
    series = [(k, lab, c, op, da, A) for k, lab, c, op, da in LINES]
    series.append(("gpu_equal_overheads", "GPU-equal, no MTP (EXP02)", "var(--mute)", 1.0, "10 4", A2))
    ly = T + 10
    for k, lab, c, op, da, src in series:
        pts = [(u, f(src.get(("deepseek_v3", u, k), {}).get("ratio_gpu_favourable"))) for u in SPEEDS]
        pts = [(u, v) for u, v in pts if not math.isnan(v)]
        if len(pts) > 1:
            d = " ".join(f"{'M' if i == 0 else 'L'}{X(u):.1f},{Y(v):.1f}" for i, (u, v) in enumerate(pts))
            s.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-opacity="{op}" stroke-width="2.5"'
                     f'{dash(da)}/>')
        for u, v in pts:
            s.append(f'<circle cx="{X(u):.1f}" cy="{Y(v):.1f}" r="4" fill="{c}" fill-opacity="{op}"><title>{lab}, {u} tok/s per user: {v:.2f}×</title></circle>')
        for u in SPEEDS:
            r = src.get(("deepseek_v3", u, k))
            if r is not None and r.get("feasible") == "False":
                s.append(f'<text x="{X(u):.1f}" y="{Y(lo)-4:.1f}" text-anchor="middle" font-size="16" fill="{c}" fill-opacity="{op}">×<title>{lab}: no feasible chassis at {u} tok/s per user</title></text>')
        s.append(f'<line x1="{W-Rr+16}" x2="{W-Rr+44}" y1="{ly}" y2="{ly}" stroke="{c}" stroke-opacity="{op}" stroke-width="2.5"'
                 f'{dash(da)}/><text x="{W-Rr+50}" y="{ly+5}" font-size="13" fill="var(--ink)">{lab}</text>')
        ly += 24
    s.append(f'<line x1="{W-Rr+16}" x2="{W-Rr+44}" y1="{ly}" y2="{ly}" stroke="var(--mute)" stroke-width="3"{PARITY_DASH}/>'
             f'<text x="{W-Rr+50}" y="{ly+5}" font-size="13" fill="var(--ink)">parity with HGX B300</text>')
    if any(r.get("feasible") == "False" for (m, u, k), r in A.items() if m == "deepseek_v3"):
        s.append(f'<text x="{W-Rr+16}" y="{ly+30}" font-size="13" fill="var(--mute)">× at the bottom: no feasible chassis</text>')
    s.append("</svg>")
    return "\n".join(s)


def main():
    A, A2 = load(R3 / "analysis.csv"), load(ROOT / "results" / "EXP02" / "analysis.csv")
    FX = {}
    if (R3 / "fixed_vs_best.csv").exists():
        FX = {(r["model"], int(r["tok_s_user"]), r["setting"]): r for r in csv.DictReader(open(R3 / "fixed_vs_best.csv"))}
    txt = json.loads((R3 / "slide_text.json").read_text())
    rows = []
    for m in NAMES:
        for u in (35, 75):
            g = lambda k: A.get((m, u, k), {})
            cell = lambda k, col="ratio_gpu_favourable": ("—" if g(k).get("feasible") != "True" else f"{f(g(k)[col]):.2f}×")
            fx = FX.get((m, u, "reference"), {})
            fxs = "—" if not fx or fx.get("fixed_feasible") != "True" else f"{f(fx['fixed_ratio_gpu_favourable']):.2f}×"
            e2 = A2.get((m, u, "gpu_equal_overheads"), {})
            rows.append([NAMES[m] if u == 35 else "", str(u),
                         f"{f(g('base').get('gpu_tok_s')):,.0f}" if g("base").get("feasible") == "True" else "—",
                         cell("base"), cell("gpu_equal_overheads"),
                         ("—" if e2.get("feasible") != "True" else f"{f(e2['ratio_gpu_favourable']):.2f}×"),
                         cell("reference"), cell("as_measured_rtx_pro"), cell("base", "ratio_gpu_strongest"),
                         cell("base", "throughput_ratio"), fxs])
    hdr = ["Model", "tok/s<br>per user", "HGX B300<br>tok/s", "Design<br>case", "GPU-equal<br>overheads",
           "GPU-equal,<br>no MTP (EXP02)", "Reference", "As measured<br>on RTX PRO", "Design case,<br>GPU-strongest",
           "Throughput<br>÷ B300", "Fixed design,<br>reference"]
    table = ("<tr>" + "".join(f"<th{' class=n' if i else ''}>{h}</th>" for i, h in enumerate(hdr)) + "</tr>" +
             "".join("<tr>" + "".join(f"<td{' class=n' if j else ''}>{c}</td>" for j, c in enumerate(r)) + "</tr>" for r in rows))
    html = f'''<section class="slide" id="exp03">
<h2>{txt["title"]}</h2>
<p>{txt["lead"]}</p>
<div class="fig">{chart(A, A2)}</div>
<p style="font-size:14px;color:var(--mute)">DeepSeek-R1 FP4, 8,192 input and 1,024 output tokens, decode only. Chassis tokens/s per dollar ÷ HGX B300 tokens/s per dollar. Both sides may use DeepSeek's multi-token-prediction (MTP) head with draft depth 0–3; acceptance fitted on measured B300 MTP runs. The B300 side is its measured MTP frontier wherever it exists.</p>
<div class="scroll"><table style="font-size:12px">{table}</table></div>
<p>{txt["meaning"]}</p>
<p class="src">Method: experiments/EXP03_mtp_both_sides_fixed_design.md (preregistered; the hidden-size overhead scaling and the Qwen3.5 GPU factor were added after the preregistration, before any case ran). MTP acceptance: tools/fit_mtp.py, results/EXP03/mtp_fit.json. Overhead scaling and GPU-model diagnosis: tools/diag_model_error.py, tools/fit_tau_scaling.py, tools/frontier_factors.py. Chassis: model/chassis.py, data/chassis_inputs.yaml <span class="tag">model</span>. GPU: InferenceX B300 decode-only runs with and without MTP (dated 2026-01-28) and the calibrated model, $425k <span class="tag">benchmark</span> <span class="tag">model</span>. "GPU-strongest" raises every model-only GPU case by the larger of DeepSeek's and Qwen3.5's measured ÷ model factors. "Fixed design": one chassis (the best DeepSeek-R1 design at 35 tok/s per user, reference setting) used for every model and speed. Results: results/EXP03/analysis.csv, fixed_vs_best.csv.</p>
</section>
'''
    SLIDE.write_text(html)
    print("wrote", SLIDE)


if __name__ == "__main__":
    main()
