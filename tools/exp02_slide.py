"""Build the EXP02 deck slide (vault deck/slides/08d_exp02.html) from results/EXP02/summary.csv."""
from __future__ import annotations

import csv
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SUM = ROOT / "results" / "EXP02" / "analysis.csv"
SLIDE = pathlib.Path.home() / "hermes-memories/20_Research/Decode_Chassis/deck/slides/08d_exp02.html"
NAMES = {"deepseek_v3": "DeepSeek-R1 (FP4)", "kimi_k2": "Kimi K2 (INT4)", "qwen3_235b": "Qwen3-235B (FP8)",
         "gpt_oss_120b": "gpt-oss-120b (MXFP4)", "llama31_70b": "Llama-3.3-70B (FP8)", "qwen35_397b": "Qwen3.5-397B (FP4)"}
SETTINGS = [("optimistic_overheads", "optimistic overheads (5 µs per layer, half the collective latency)"),
            ("base", "design case (20 µs per layer)"),
            ("reference", "reference (53 µs per layer, 62 % memory efficiency)"),
            ("as_measured_rtx_pro", "as measured on RTX PRO 6000 (49 % memory efficiency, 3× collective latency)")]


def load():
    rows = list(csv.DictReader(open(SUM)))
    return {(r["model"], int(r["tok_s_user"]), r["setting"]): r for r in rows}


def fnum(x):
    return float(x) if x not in ("", None, "None") else float("nan")


def chart(R, speed):
    models = list(NAMES)
    W_, H_, L, Rr, T, B = 1000, 60 + 40 * len(models), 260, 30, 34, 36
    lo, hi = 0.1, 10.0
    X = lambda v: L + (W_ - L - Rr) * (math.log10(min(max(v, lo), hi)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_} {H_}" role="img" aria-label="Chassis tokens per '
         f'dollar divided by HGX B300 tokens per dollar at {speed} tokens per second per user, per model, on a log scale">',
         f'<rect width="{W_}" height="{H_}" fill="var(--card)"/>']
    for v in (0.1, 0.2, 0.5, 1, 2, 5, 10):
        s.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H_-B}" stroke="{"var(--ink)" if v == 1 else "var(--line)"}"'
                 f' stroke-width="{2 if v == 1 else 1}"/><text x="{X(v):.1f}" y="{H_-B+18}" text-anchor="middle" font-size="14" fill="var(--mute)">{v:g}×</text>')
    s.append(f'<text x="{X(1)+6:.1f}" y="{T-12}" font-size="14" fill="var(--ink)">parity with HGX B300 →</text>')
    shapes = {"optimistic_overheads": ("var(--blue)", 0.35), "base": ("var(--blue)", 1.0),
              "reference": ("var(--ink)", 1.0), "as_measured_rtx_pro": ("var(--orange)", 1.0)}
    for i, m in enumerate(models):
        y = T + 20 + 40 * i
        s.append(f'<text x="{L-12}" y="{y+5}" text-anchor="end" font-size="15" fill="var(--ink)">{NAMES[m]}</text>')
        vals = [(k, fnum(R.get((m, speed, k), {}).get("ratio_gpu_favourable"))) for k, _ in SETTINGS]
        good = [v for _, v in vals if not math.isnan(v)]
        if good:
            s.append(f'<line x1="{X(min(good)):.1f}" x2="{X(max(good)):.1f}" y1="{y}" y2="{y}" stroke="var(--line)" stroke-width="6" stroke-linecap="round"/>')
        for k, v in vals:
            if math.isnan(v):
                continue
            c, op = shapes[k]
            s.append(f'<circle cx="{X(v):.1f}" cy="{y}" r="7" fill="{c}" fill-opacity="{op}"><title>{NAMES[m]}, {k}: {v:.2f}×</title></circle>')
    s.append("</svg>")
    return "\n".join(s)


def main():
    R = load()
    key = lambda m, u, k: R.get((m, u, k), {})
    ds = {u: key("deepseek_v3", u, "base") for u in (20, 35, 50)}
    rows_html = []
    for m in NAMES:
        for u in (20, 35, 50):
            b = key(m, u, "base")
            if not b:
                continue
            cells = [NAMES[m] if u == 20 else "", f"{u}", f"{fnum(b['gpu_tok_s_favourable']):,.0f}", f"{fnum(b['chassis_tok_s']):,.0f}",
                     f"${fnum(b['chassis_price_usd'])/1e3:,.0f}k"]
            for k, _ in SETTINGS:
                v = fnum(key(m, u, k).get("ratio_gpu_favourable"))
                cells.append("—" if math.isnan(v) else f"{v:.2f}×")
            cells.append(b.get("design", "").replace(" (pad-limited)", ""))
            rows_html.append("<tr>" + "".join(f"<td{' class=n' if 0 < j < 9 else ''}>{c}</td>" for j, c in enumerate(cells)) + "</tr>")
    hdr = ("<tr><th>Model</th><th class=n>tok/s<br>per user</th><th class=n>HGX B300<br>tok/s</th><th class=n>Chassis<br>tok/s</th>"
           "<th class=n>Chassis<br>price</th><th class=n>Optimistic</th><th class=n>Design<br>case</th><th class=n>Reference</th>"
           "<th class=n>As measured<br>on RTX PRO</th><th>Best design (design case)</th></tr>")
    html = f'''<section class="slide" id="exp02">
<h2>First answer: TITLE_PLACEHOLDER</h2>
<p>LEAD_PLACEHOLDER</p>
<div class="fig">{chart(R, 35)}</div>
<p style="font-size:14px;color:var(--mute)">Chassis tokens/s per dollar ÷ HGX B300 tokens/s per dollar at 35 tok/s per user. Pale blue: optimistic overheads (5 µs per layer, half NVLink collective latency); blue: design case (20 µs); black: reference (53 µs, the GPU's fitted value, and 62 % memory efficiency); orange: as measured on RTX PRO 6000 (49 %, 3× collective latency). GPU-favourable: model-only GPU cases scaled up by DeepSeek's measured ÷ model factor (1.27, 1.65, 1.94 at 20, 35, 50 tok/s per user). This is deliberately generous to the GPU and can make its modelled throughput rise with speed, as for gpt-oss.</p>
<div class="scroll"><table style="font-size:13px">{hdr}{"".join(rows_html)}</table></div>
<p>MEANING_PLACEHOLDER</p>
<p class="src">Method: experiments/EXP02_chassis_vs_hgx_b300.md (preregistered; the RTX PRO 6000 case was added after). Chassis: model/chassis.py with data/chassis_inputs.yaml (die cost from wafer price and yield, memory, boards, fabric, host, power and cooling, OEM margin), timed with the EXP01 step model <span class="tag">model</span>. GPU: the better of the measured InferenceX B300 frontier (linearly interpolated) and the calibrated model, server $425k (volume new price; $400–500k range) <span class="tag">benchmark</span> <span class="tag">model</span>. 8,192 input and 1,024 output tokens, decode only. Results: results/EXP02/analysis.csv; independent review results/EXP02/review_1.md.</p>
</section>
'''
    T = ("the chassis wins on paper only when everything goes its way; at realistic overheads it loses on DeepSeek-R1")
    LEAD = ("We searched about 9,000 chassis designs per case under the B300's 10 rack units and 14 kW. Each design was priced "
            "bottom-up from sourced inputs: die cost from wafer price and yield, a pad-limited die edge for the memory interfaces, "
            "GDDR7 at $15/GB, 112G SerDes, switch ports and cables, host, power and cooling, and margins. Each was timed with the "
            "calibrated step model. Against it stands the B300: the better of its measured and modelled decode throughput, "
            "at a volume price of $425k. GDDR7 wins every case. For DeepSeek-R1 at 35 tok/s per user the best chassis "
            "(64 chips × 12 GDDR7, 98 TB/s, $171k, 12.5 kW) delivers <b>0.35× the B300's tokens/s</b>. Per dollar it reaches "
            "<b>0.88×</b> in our design case, <b>0.72×</b> with the GPU's per-layer overhead, and <b>0.22×</b> with the "
            "efficiencies measured on the RTX PRO 6000 <span class=\"tag\">model</span>.")
    MEAN = ("<b>What this means.</b> The preregistered verdict is <b>conditional, leaning refute</b>. For DeepSeek-R1 the chassis "
            "beats B300 per dollar (1.39×) only with optimistic overheads: 5 µs per layer, Ethernet collectives at half "
            "NVLink's latency and HBM-like GDDR7 efficiency, none of them demonstrated. Four-year energy and facility cost (0.73×), "
            "design cost at realistic volume (0.48× at 2,000 chassis) and per-kW throughput (0.39×) all count against it. The "
            "grouped-query and hybrid models (gpt-oss, Qwen3.5) still show 1.6–2.3×, because 98 TB/s of GDDR7 costs far less than "
            "64 TB/s of HBM. But their GPU side is modelled, not measured, and the gain shrinks with the attained memory efficiency. "
            "A first check against measured GB200 and GB300 decode-only runs shows the model's GPU error for these models is "
            "about ±2×: it under-rates GPUs on Qwen3.5 by 2–4×, which cuts Qwen3.5's advantage to about 1.35×, and over-rates "
            "them on gpt-oss. "
            "An independent review found one capacity bug, now fixed, and pushed the GPU baseline harder (volume price, linear "
            "interpolation, energy, design cost). Next: speculative decoding on both sides, and checking the grouped-query models "
            "against measured decode-only GPU runs.")
    return html.replace("TITLE_PLACEHOLDER", T).replace("LEAD_PLACEHOLDER", LEAD).replace("MEANING_PLACEHOLDER", MEAN)


if __name__ == "__main__":
    SLIDE.write_text(main())
    print("wrote", SLIDE)
