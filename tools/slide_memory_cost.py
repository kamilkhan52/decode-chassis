#!/usr/bin/env python3
"""Slide: memory cost per unit of bandwidth (writes vault slide 08_memory_cost.html)."""
import math
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model.memory_cost import table  # noqa: E402

OUT = pathlib.Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/deck/slides/08_memory_cost.html")
commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
rows = table()
HGX_PRICE, HGX_BW = 500_000, 64_000          # USD mid [analyst/list, prices.csv]; GB/s [vendor spec]
sys_per_gbs = HGX_PRICE / HGX_BW
PRE_SURGE_PER_GB = 350 / 64                   # 64 GB RDIMM ~$350, Sep 2025 (Fusion Worldwide, prices.csv)

W, H, L, R, T = 1100, 60 + 44 * len(rows), 430, 40, 40
xmin, xmax = 0.1, 1000
px = lambda v: L + (math.log10(v) - math.log10(xmin)) / (math.log10(xmax) - math.log10(xmin)) * (W - L - R)
parts = []
for v in [0.1, 1, 10, 100, 1000]:
    parts.append(f'<line x1="{px(v):.1f}" x2="{px(v):.1f}" y1="{T-10}" y2="{H-30}" stroke="var(--line)"/>')
    parts.append(f'<text x="{px(v):.1f}" y="{H-8}" text-anchor="middle" font-size="16" fill="var(--mute)">${v:g}</text>')
parts.append(f'<line x1="{px(sys_per_gbs):.1f}" x2="{px(sys_per_gbs):.1f}" y1="{T-24}" y2="{H-30}" stroke="var(--orange)" stroke-width="2.5" stroke-dasharray="6 4"><title>Whole HGX B300 server: ${sys_per_gbs:.2f} per GB/s</title></line>')
parts.append(f'<text x="{px(sys_per_gbs)+8:.1f}" y="{T-12}" font-size="16" fill="var(--ink)">Whole HGX B300 server, ${sys_per_gbs:.1f} per GB/s</text>')
for i, r in enumerate(rows):
    y = T + 20 + i * 44
    parts.append(f'<text x="{L-14}" y="{y+6}" text-anchor="end" font-size="16" fill="var(--ink)">{r["label"]}</text>')
    parts.append(f'<line x1="{px(r["low"]):.1f}" x2="{px(r["high"]):.1f}" y1="{y}" y2="{y}" stroke="var(--blue)" stroke-width="4" stroke-linecap="round"/>')
    parts.append(f'<circle cx="{px(r["mid"]):.1f}" cy="{y}" r="7" fill="var(--blue)" stroke="var(--card)" stroke-width="2">'
                 f'<title>{r["label"]}: ${r["low"]:.2f}–{r["high"]:.2f} per GB/s (mid ${r["mid"]:.2f}); sweep {r["sweep_ms"]:.0f} ms</title></circle>')
    parts.append(f'<text x="{px(r["high"])+12:.1f}" y="{y+6}" font-size="15" fill="var(--mute)">{r["sweep_ms"]:,.0f} ms</text>')
svg = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Range chart on a logarithmic scale of memory-device cost per GB/s of bandwidth, '
       f'from GDDR7 and HBM3e near 0.5 dollars to DDR5 RDIMM capacity builds above 100 dollars">' + "".join(parts) + "</svg>")
hbm = next(r for r in rows if r["key"] == "hbm3e_12h")
r16 = next(r for r in rows if r["key"] == "rdimm_16gb")
lp = next(r for r in rows if r["key"] == "lpddr5x_x16_die")
g7 = next(r for r in rows if r["key"] == "gddr7_32gbps")
tab = "".join(f"<tr><td>{r['label']}</td><td class='n'>{r['sweep_ms']:,.0f}</td><td class='n'>${r['usd_per_gb_mid']:.0f}</td>"
              f"<td class='n'>${r['low']:.2f}–{r['high']:.2f}</td><td class='n'>${r['mid']*HGX_BW/1e3:,.0f}k</td></tr>" for r in rows)
html = f"""<section class="slide" id="memory-cost">
<h2>At contract prices, DDR5 RDIMMs cost 14–56 times more than HBM per unit of bandwidth; LPDDR5X and GDDR7 stay within reach</h2>
<p>A memory's cost per GB/s is its price per GB times its <b>sweep time</b>: the smallest practical capacity divided by its bandwidth. Decode can use only about 20–50 ms of sweep (previous slides). An RDIMM's smallest practical module (16 GB on a 51.2 GB/s channel) sweeps in 312 ms, so it pays for about ten times more gigabytes than decode can read. In December 2026 DDR5 also costs more per GB than HBM3e under long-term contracts ($22–52 against $12–18) <span class="tag">analyst estimate</span>. Even at the September 2025 pre-surge price (about ${PRE_SURGE_PER_GB:.1f}/GB), a 16 GB RDIMM would cost ${PRE_SURGE_PER_GB*0.3125:.1f} per GB/s, about {PRE_SURGE_PER_GB*0.3125/hbm['mid']:.0f}× HBM <span class="tag">estimate</span>.</p>
<div class="fig">{svg}</div>
<div class="scroll"><table>
<tr><th>Memory</th><th class="n">Sweep<br>time (ms)</th><th class="n">$/GB,<br>mid</th><th class="n">$ per GB/s,<br>low–high</th><th class="n">Memory cost for<br>64 TB/s, mid</th></tr>
{tab}
</table></div>
<p><b>What this means:</b> a chassis built on DDR5 RDIMMs cannot match an HGX B300's bandwidth for less money. Its DRAM alone (16 GB modules, ${r16['low']*HGX_BW/1e3:,.0f}k–{r16['high']*HGX_BW/1e3:,.0f}k) costs about as much as the whole GPU server (about $500k). The viable versions of the idea use <b>LPDDR5X</b> (about ${lp['mid']*HGX_BW/1e3:,.0f}k of memory for 64 TB/s) or <b>GDDR7</b> (about ${g7['mid']*HGX_BW/1e3:,.0f}k), with chips that carry many narrow channels. That is Positron Asimov's route. Against the GPU's ${sys_per_gbs:.1f} per GB/s for the whole server, an LPDDR5X design leaves about ${sys_per_gbs - lp['mid']:.0f} per GB/s for compute, packaging, boards, links and margin. RDIMMs remain useful as a capacity tier for parked sessions and model images.</p>
<p class="src">Memory-device cost only (no PHY, controller, compute, board or power). Prices from vault assets/prices.csv, built 2026-12-04: HBM3e $15/GB (BofA, Fubon, DigiTimes); DDR5 RDIMM $22–25 contract (mid $24), $39 retail, $52 spot per GB (Counterpoint, TrendForce, DRAMeXchange, retail trackers); LPDDR5X $13–21/GB (BofA/UBS, TrendForce); MRDIMM-8800 64 GB $2,400–3,500; HGX B300 about $500k (American Compute, Supermicro store) <span class="tag">analyst estimate</span>. <b>GDDR7 has no contract price; $10–23/GB (mid $15) rests on mid-2026 supply-chain reports (2 GB part about $20) and the GDDR6 spot price</b> (assets/prices_additions_2026-12-04b) <span class="tag">press report</span> <span class="tag">estimate</span>. Device bandwidths: JEDEC rates; HBM3e stack = B300's 8 TB/s ÷ 8 stacks. Two DIMMs per channel at 4,000 MT/s per the Gigabyte EPYC 9005 board specification. model/memory_cost.py, commit {commit} <span class="tag">model</span>.</p>
</section>
"""
OUT.write_text(html)
print("wrote", OUT, f"sys ${sys_per_gbs:.2f}/GBps")
