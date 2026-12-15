# EXP73 stage 2(b) part 1 review (fresh Opus 5.5, 2026-12-15)

**Verdict: stands with changes.** The conclusion (groups do not change the answer) holds, and gets stronger with fix 1.

**Changes**
1. **Enclosure not scaled.** `patch_envelope` scales `host_usd`/`host_w` by N but not `system.mechanical_usd` ($5k mid, plus margin), so N 4U trays pay for one enclosure. I reran it with `mechanical_usd` x N (N hosts, mid): **mesh x4 0.8064, equal to the single box (0 %, not +2.1 %)**; **torus x4 0.827 (-8.0 %, not -6.2 %)**. From the enclosure share per box, torus x2 comes to about -8 % and x3 about -13 %. The "+1-2 % from sharing fixed parts" is this slip. `c4_group = (price + kW x $6,297) / pkg_factor` inherits the same under-charge, about 2.7 % of a box per extra tray, so the NVL72-rack per-$ ratios drop slightly.
2. **The mesh groups have no links between cliques.** `fabric.build('fullmesh_groups')` makes `links = chips x 7/2`, which is wiring inside each clique only. The preregistration's "joined" joins nothing. State that the mesh rows are a bookkeeping control (N disconnected boxes), not a test of a larger domain.
3. **Torus mechanism: write "mainly".** I confirmed that a (3,3) replica keeps a wrap only on a full axis: in 3x6 and 3x9 it keeps the row wrap, in 6x6 none. But R1 is 0.67 at x2 and 0.63 at x3, which have the same wrap pattern, so width choice and N-host cost also contribute.

**Checked and fine**
- Rule (claims 1, 7): the best gain is under 10 % (0 % after fix 1), and the best NVL72-rack per-$ ratio is 0.82 (single box), below 1.0. "Does not change the answer" follows from the preregistered rule.
- One-host reading (claim 4): +16 % (about +14 % after fix 1) is front-end sharing, as in EXP71, not a domain gain.
- Rack arithmetic (claim 5): `kw_group`, whole groups per 135 kW and 40 U, and the $25k rack all match stage 1 and 2(a). Stranded power affects only tokens per rack, which is not gated.
- Envelope patch (claim 6): host cost sits in `parts`, so it carries `oem_margin` consistently. The 14 kW rule becomes 14·N, the same per box. Scaling `rack_units` loosens the board-area check, which is harmless (about 0.05 m² per box). There are no switch trays. A wrap reach of 1.1 m (under 2 m) is plausible for stacked trays [estimate].

**Fairer group.** A 3x3xN torus (each tray a full 3x3 torus, links between trays on a third axis) would keep the in-plane wraps. The evaluator is 2D only, and at 64 lanes degree 6 cuts links from 16 to 10 lanes. Upper bound: each workload's best of single box and torus x4 (0.76, 0.95, 1.10, 0.89 against 0.76, 0.95, 1.08, 0.84) gives **+1.9 %**, before enclosure cost or narrower links. That is far below +10 %, so the conclusion is robust.

**Reading:** stacked-tray domains buy nothing per four-year $ in this model. The single 4U box stays the best unit, and deprioritising part 2 (AISim replay) is justified.
