#!/usr/bin/env python3
"""Slide: useful capacity = bandwidth x time per output token.

Writes the vault slide fragment deck/slides/06_capacity_bandwidth.html with an inline SVG chart.
Numbers come from data/specs.yaml (HGX B300) and model/decode_step.py (bytes per step).
Run: python3 -B tools/fig_capacity_bandwidth.py
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import yaml  # noqa: E402

from model.decode_step import step_bytes  # noqa: E402

OUT = pathlib.Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/deck/slides/06_capacity_bandwidth.html")
S = yaml.safe_load((ROOT / "data" / "specs.yaml").read_text())
b300 = S["gpu_systems"]["hgx_b300"]
BW = b300["hbm_bw_total_tbs"]["value"]          # TB/s
CAP = b300["hbm_total_tb"]["value"]             # TB
EFF = 0.7                                        # assumed attained fraction of peak [estimate]
CH_BW = 0.0512                                   # TB/s per DDR5-6400 channel
n_ch = BW / CH_BW
DDR_CAP = n_ch * 64 / 1000                       # TB with one 64 GB RDIMM per channel
t_star_ms = CAP / (BW * EFF) * 1e3
commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                        text=True).stdout.strip()

# DeepSeek-V3 check: at batch 1024 nearly every expert is touched, so the step reads ~all weights.
ds = step_bytes("deepseek_v3", 1024, 8192)
ds_w_gb = ds.weight_bytes / 1e9

# Chart geometry
W, H, L, R, T, B = 1100, 400, 70, 30, 20, 64
x0, x1 = 0, 150      # ms
y0, y1 = 0, 7        # TB
px = lambda x: L + (x - x0) / (x1 - x0) * (W - L - R)
py = lambda y: H - B - (y - y0) / (y1 - y0) * (H - T - B)

parts = []
# grid + axes
for yt in range(0, 8):
    parts.append(f'<line x1="{L}" x2="{W-R}" y1="{py(yt):.1f}" y2="{py(yt):.1f}" stroke="var(--line)" stroke-width="1"/>')
    parts.append(f'<text x="{L-10}" y="{py(yt)+5:.1f}" text-anchor="end" font-size="17" fill="var(--mute)">{yt}</text>')
for xt in range(0, 151, 25):
    parts.append(f'<text x="{px(xt):.1f}" y="{H-B+24}" text-anchor="middle" font-size="17" fill="var(--mute)">{xt}</text>')
parts.append(f'<text x="{(L+W-R)/2:.0f}" y="{H-12}" text-anchor="middle" font-size="18" fill="var(--ink)">Time per output token, per user (milliseconds)</text>')
parts.append(f'<text x="18" y="{(T+H-B)/2:.0f}" transform="rotate(-90 18 {(T+H-B)/2:.0f})" text-anchor="middle" font-size="18" fill="var(--ink)">Data (terabytes)</text>')
# shaded capacity-bound region
parts.append(f'<rect x="{px(t_star_ms):.1f}" y="{T}" width="{px(x1)-px(t_star_ms):.1f}" height="{H-T-B}" fill="var(--soft)"/>')
parts.append(f'<text x="{px(t_star_ms)+12:.1f}" y="{T+22}" font-size="17" fill="var(--mute)">GPU is capacity-bound here: part of its bandwidth idles</text>')
parts.append(f'<text x="{px(t_star_ms)-12:.1f}" y="{T+22}" text-anchor="end" font-size="17" fill="var(--mute)">bandwidth-bound</text>')
# readable-per-step line
pts = " ".join(f"{px(t):.1f},{py(BW*EFF*t/1000):.1f}" for t in range(0, 151, 5) if BW*EFF*t/1000 <= y1)
tmax = min(y1 / (BW * EFF) * 1000, x1)
pts += f" {px(tmax):.1f},{py(BW*EFF*tmax/1000):.1f}"
parts.append(f'<polyline points="{pts}" fill="none" stroke="var(--blue)" stroke-width="2.5"><title>Readable per step at 64 TB/s x 70%: {BW*EFF:.1f} GB per ms</title></polyline>')
parts.append(f'<text x="{px(112):.1f}" y="{py(BW*EFF*0.112)-6:.1f}" font-size="18" fill="var(--ink)" text-anchor="end">Data an HGX B300 can read in one step (64 TB/s at 70%)</text>')
# capacity line
parts.append(f'<line x1="{L}" x2="{W-R}" y1="{py(CAP):.1f}" y2="{py(CAP):.1f}" stroke="var(--orange)" stroke-width="2.5"><title>HGX B300 HBM capacity: {CAP} TB</title></line>')
parts.append(f'<text x="{W-R-4}" y="{py(CAP)-8:.1f}" text-anchor="end" font-size="18" fill="var(--ink)">HGX B300 memory capacity, {CAP} TB</text>')
parts.append(f'<circle cx="{px(t_star_ms):.1f}" cy="{py(CAP):.1f}" r="6" fill="var(--ink)"><title>Crossover at {t_star_ms:.0f} ms</title></circle>')
parts.append(f'<text x="{px(t_star_ms)+10:.1f}" y="{py(CAP)+22:.1f}" font-size="18" font-weight="700" fill="var(--ink)">{t_star_ms:.0f} ms</text>')
svg = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Line chart: data readable per decode step by an HGX B300 rises linearly '
       f'with time per token and crosses its {CAP} TB capacity at {t_star_ms:.0f} ms">' + "".join(parts) + "</svg>")

html = f"""<section class="slide" id="capacity-bandwidth">
<h2>In decode, useful memory capacity is bandwidth × time per token</h2>
<div class="cols">
<div>
<p>At each decode step the system reads every resident byte: once the batch reaches a few hundred, a mixture-of-experts model touches nearly all its experts (DeepSeek-V3 at batch 1,024 reads {ds_w_gb:.0f} GB of its 671 GB of weights per step <span class="tag">model</span>), and every active request's KV cache is read in full. So the capacity a decode system can <i>use</i> is about bandwidth × efficiency × time per token.</p>
<p>An HGX B300 can read its whole {CAP} TB in about {t_star_ms:.0f} ms <span class="tag">model</span>. A DDR5-6400 chassis with the same 64 TB/s needs about {n_ch:,.0f} channels; with one 64 GB RDIMM per channel it holds {DDR_CAP:.0f} TB, roughly {DDR_CAP/(BW*EFF*0.05):.0f} times what it can read in a 50 ms step <span class="tag">estimate</span>.</p>
</div>
<div>
<p><b>What this means:</b> extra DRAM capacity does not raise decode throughput by itself. The chassis has to win on <b>cost per unit of bandwidth</b>. Capacity pays only where reads are sparse: sparse attention (DeepSeek-V3.2 reads the full KV of only 2,048 selected tokens per step, plus a small index key for every token), mixture-of-experts models at small batch per chip, and KV caches of paused sessions such as agents waiting on tools.</p>
</div>
</div>
<div class="fig">{svg}</div>
<p class="src">HGX B300: 2.1 TB total HBM <span class="tag">vendor spec</span> (nvidia.com/en-us/data-center/hgx, accessed 2026-12-04); 8 TB/s per GPU <span class="tag">benchmark site</span> (inferencex.semianalysis.com/chips/b300). The 70 % attained-bandwidth factor is an assumption to be calibrated in Phase 6 <span class="tag">estimate</span>. Bytes per step from model/decode_step.py (commit {commit}) with uniform expert routing, FP8 weights and KV, 8k context <span class="tag">model</span>. DDR5-6400 channel = 51.2 GB/s <span class="tag">JEDEC</span>.</p>
</section>
"""
OUT.write_text(html)
print(f"wrote {OUT}  t*={t_star_ms:.1f} ms  channels={n_ch:.0f}  ddr_cap={DDR_CAP:.0f} TB  ds_weights_read={ds_w_gb:.0f} GB")
