# EXP73 stage 2(a) review (fresh Opus 5.5, 2026-12-15)

**Verdict: stands with changes.** The code reproduces the printed numbers (0.375 per rack, 0.821 per four-year $ at mid, 1.046 at the GPU-unfavourable corner, "in between"). The arithmetic and the rule are applied correctly, but the headline is fragile.

**(1) Tokens basis.** This is consistent: chassis ÷ NVL72 per rack (0.375) ≈ the stage-1 chassis ÷ B300 rack figure (0.365) ÷ (72/80 × the geometric-mean ratio 1.08). Drafts are not double counted, because the GB300/B300 ratio is dimensionless. One assumption is untested: EXP41's Qwen3 and Llama ratios come from layouts without drafts (d=0), and they are applied to v5.8's B300 with drafts (Qwen3: 71.1k against 30.7k tok/s per server). Llama's 1.07 at mid exists only because the floor holds GB300 at B300's rate.

**(2) Cost scope.** The two sides are symmetric. The NVL72 price holds its rack and cooling content. The chassis pays $25k for its rack plus $370/kW, a figure derived from Morgan Stanley's NVL72 cooling content. Hosts and NICs are in both prices. Neither side is charged a top-of-rack switch, a CDU or prefill networking. A 9-chip box serves its own instance, so no inter-box fabric is missing. Charging the chassis at provisioned kW and the NVL72 at typical kW is GPU-favourable and inherited from EXP41.

**(3) Corner stacking: one-sided relative to EXP41.** The preregistration names chassis-favourable packaging, so the rule is followed as written. But EXP41's corner, which this rule says it copies, moved only the GPU side, and the added chassis step is what carries the result over 1.0:

| Corner variant (torus) | Per four-year $ |
|---|---|
| as run | 1.046 |
| packaging mid ($4.97M, 142 kW) | **0.993 (refuted)** |
| NVL72 high price only, 135 kW | 0.986 |

The low case also puts 11 boxes (144 kW) in a 155 kW rack, more power than the NVL72's 142 kW.

**(4) Verdict and flips.** "In between" is correctly derived: best mid 0.821 < 0.9, best corner 1.046 ≥ 1.0. Only the torus clears 1.0 (the mesh is at 0.936), and by 4.6 %. It becomes *refuted* with mid packaging at the corner, or with a chassis-side traffic loss above 4.4 %.

The 0.81 / 0.87 replay figures are **superseded**. EXP70 re-based them (they had divided by the HBM4 seed's factor). On EXP70's bases the torus keeps 0.92 (chat, no drafts), 0.963 (coding, no drafts) or 0.99–1.03 (with drafts, like-for-like) of its modelled Qwen3 ratio. Applied to the corner:

| Basis | Corner | Verdict |
|---|---|---|
| chat, no drafts | 0.96 | refuted |
| coding, no drafts | 1.007 | in between |
| with drafts | 1.04–1.08 | in between |

At mid this gives 0.76–0.85. These are Qwen3-only factors applied to a four-workload mean. EXP41 made the traffic-corrected reading its primary; making the model reading primary here deviates in the GPU-unfavourable direction, and the note should say so.

**(5) Code.** No bugs found. Minor: `gm()` silently drops zero or missing workloads (assert four), and the JSON omits the corner definitions and the EXP70 factor that the preregistration says to quote.

**Changes required (reporting only, no rerun):**
1. Headline: "in between by the preregistered rule, on the refuted boundary: 1.046 at the stacked corner, 0.993 with mid packaging, 0.986 at the NVL72 high price alone." Show the mid-packaging corner beside the stacked one in the note and on the slide.
2. Quote the EXP70 traffic reading (0.92–1.03 × model on Qwen3: corner 0.96–1.08, mid 0.76–0.85), not 0.81 / 0.87.
3. Record the drafts-basis assumption in the GB300/B300 ratio as an untested GPU-side risk.
4. Tokens per rack (0.375×; 2.7 chassis racks per NVL72 rack) stand as written.
5. Add the four-workload assert and write the corner definitions into `stage2_nvl72.json`.
