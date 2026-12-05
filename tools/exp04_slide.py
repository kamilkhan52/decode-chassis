"""Tables for the EXP04 deck slide (vault deck/slides/08f_exp04.html), from results/EXP04/summary.json.
Usage: python3 -B tools/exp04_slide.py > /tmp/exp04_tables.html   (the prose around them is written by hand)
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "results" / "EXP04" / "summary.json").read_text())
NAMES = {"deepseek_v3": "DeepSeek-R1 (FP4)", "kimi_k2": "Kimi K2 (INT4)", "qwen3_235b": "Qwen3-235B (FP8)",
         "gpt_oss_120b": "gpt-oss-120b (MXFP4)", "llama31_70b": "Llama-3.3-70B (FP8)", "qwen35_397b": "Qwen3.5-397B (FP4)"}
SET = {"optimistic_overheads": "Optimistic overheads (8 µs; EXP03: 5 µs)", "base": "Design case (20 µs)",
       "gpu_equal_overheads": "GPU-equal overheads (53 µs)", "reference": "Reference (53 µs, 62 % efficiency)",
       "sober": "Sober (reference, 1.5× collectives)", "as_measured_rtx_pro": "As measured on RTX PRO 6000",
       "reference_alpha_low": "Reference, MTP acceptance 0.62", "reference_alpha_high": "Reference, MTP acceptance 0.79"}
CH = {"v2": "EXP03 inputs (v2)", "compute_energy": "+ sourced compute energy (0.23 pJ/FLOP mid)",
      "gddr7_30": "+ GDDR7 at 30 Gb/s (was 32)", "serdes": "+ sourced SerDes energy and die edge",
      "lpddr_shoreline": "+ LPDDR5X die edge", "grid": "+ FLOP-per-byte grid to 1,000",
      "v3 (all changes)": "All changes together (v3)"}
rows = {(r["model"], r["tok_s_user"], r["setting"]): r for r in S["rows"]}


def x(v):
    return "—" if v is None else f"{v:.2f}×"


out = ['<div class="scroll"><table style="font-size:12px"><tr><th>DeepSeek-R1 FP4, MTP on both sides</th>'
       + "".join(f"<th class=n>{u} tok/s<br>per user</th>" for u in (20, 35, 50, 75, 100))
       + "<th class=n>35 tok/s:<br>EXP03</th><th class=n>35 tok/s:<br>throughput</th><th class=n>35 tok/s:<br>4-year cost</th></tr>"]
for s, label in SET.items():
    cells = []
    for u in (20, 35, 50, 75, 100):
        r = rows.get(("deepseek_v3", u, s))
        cells.append(x(r.get("per_usd")) if r and r["feasible"] else "infeasible" if r else "")
    r35 = rows.get(("deepseek_v3", 35, s), {})
    b = "<b>" if s == "gpu_equal_overheads" else ""
    eb = "</b>" if b else ""
    out.append(f"<tr><td>{b}{label}{eb}</td>" + "".join(f"<td class=n>{b}{c}{eb}</td>" for c in cells)
               + f"<td class=n>{x(r35.get('exp03_per_usd'))}</td><td class=n>{x(r35.get('throughput'))}</td>"
               + f"<td class=n>{x(r35.get('four_year'))}</td></tr>")
out.append("</table></div>")
out.append('<div class="cols"><div><table style="font-size:12px"><tr><th>Change (DeepSeek-R1, 35 tok/s per user, GPU-equal)'
           '</th><th class=n>Tokens/s per $<br>÷ B300</th><th class=n>Throughput<br>÷ B300</th><th>Best design</th></tr>')
for a in S["attribution"]:
    out.append(f"<tr><td>{CH.get(a['change'], a['change'])}</td><td class=n>{x(a['per_usd'])}</td>"
               f"<td class=n>{x(a['throughput'])}</td><td style='font-size:11px'>{a['design']}</td></tr>")
out.append("</table></div><div><table style='font-size:12px'><tr><th>Other models, 35 tok/s per user (GPU side model-only)</th>"
           "<th class=n>Design<br>case</th><th class=n>GPU-equal</th><th class=n>Reference</th><th class=n>EXP03<br>GPU-equal</th></tr>")
for m in ("kimi_k2", "qwen3_235b", "gpt_oss_120b", "llama31_70b", "qwen35_397b"):
    g = lambda s: rows.get((m, 35, s), {})
    out.append(f"<tr><td>{NAMES[m]}</td><td class=n>{x(g('base').get('per_usd'))}</td>"
               f"<td class=n>{x(g('gpu_equal_overheads').get('per_usd'))}</td><td class=n>{x(g('reference').get('per_usd'))}</td>"
               f"<td class=n>{x(g('gpu_equal_overheads').get('exp03_per_usd'))}</td></tr>")
out.append("</table></div></div>")
print("\n".join(out))
