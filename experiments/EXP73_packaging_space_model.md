# EXP73: packaging and space model, rack results at fixed rack power (Kamil's direction 2, 13 Dec)

Status: **preregistered 2026-12-15 03:47 PT (Claude Opus 5.5, research lane), stage 1 (box height, rack at fixed power against
B300 racks) only; NVL72 rack and the multi-tray group are stage 2 (next session).** Inputs: `data/packaging_inputs.yaml` from
`docs/lit/N_packaging_space.md` ("Inputs to use", sourcing pass 03:37–03:43). Calibration done before any chassis score
(below). No chassis design has been scored.

## Why
The evaluator's only space rule is board area (`model/chassis.py` line ~171: `board_m2 ≤ rack_units × board_m2_per_u`) plus
14 kW per 10U box. For the HBM designs the board area is tiny (packages hold the memory), so they "use" about 0.3U, and the
box's real height is set by heat, which the model never charges. Every "same space" statement so far (0.29–0.72× the B300's
tokens per 10U box) assumes a 10U box. Kamil asked for a packaging model with each design's height in U and rack results at
a fixed rack power.

## Model (to implement as `model/packaging.py`; the evaluator keeps its scores, the packaging model is a second layer)
For a built design `b` (`model/chassis.build`): n compute packages of power P_pkg each, memory devices on the board, board
area A, provisioned power P_box, a fabric with L switch lanes.
1. **Cooling class.** Air if P_pkg ≤ the air limit per package (input, about 1.0–1.2 kW) and the box ≤ the air kW per U
   times its height; otherwise direct liquid. Both are scored where both are possible.
2. **Height in U** = max over three limits, rounded up to whole trays, plus fixed U:
   - heat: P_box ÷ (kW per U for the class);
   - packages: n ÷ (packages per tray for the class and P_pkg) × tray height (an OAM-class module or a package with its
     cold plate; GDDR7 / LPDDR5X boards also by board area per sled);
   - board area: A ÷ usable board area per U;
   - fixed: switch tray(s) (EXP40's tray rule), the front-end share (EXP71 review floor: a real PCIe root per box plus a
     share of a front-end server), power shelves (liquid racks) or PSUs (air).
3. **Cost.** Replace `mechanical_usd` and `psu_cooling_usd_per_w` with per-tray fixed costs (enclosure, PSUs or power
   shelf share, fans or cold plates and manifolds, management) and, for liquid, a cooling cost per kW (cold plates,
   manifolds, CDU share). Four-year cost as before (purchase + kW × $6,297).
4. **Rack at fixed power.** Racks of 42–48U at 45 kW (air) and 135 kW (liquid). Boxes per rack = min(floor(P_rack ÷ P_box),
   floor(usable U ÷ height)); a box may also be built to fill a rack (multi-tray group, item 6). Per rack: tokens/s, tokens
   per kW, tokens per four-year $ (purchase + rack fixed + power), against (a) B300 racks (air: Supermicro-style four 8U
   nodes at about 60 kW, or three at 45 kW; liquid B300 variants if public) and (b) a GB300 NVL72 rack (EXP41's measured
   frontier, $3.7–4.97M, 135 kW).
5. **Designs.** HBM3E 9-chip torus and 8-chip full mesh at 330 FLOP/byte (EXP69), HBM4 9-chip torus (EXP69/70), GDDR7 via
   chiplets (EXP43/69), the hand design, EXP71's best CXL box; each with its four-workload score (v5.8, drafts on both sides)
   and per-workload tokens; replayed traffic factors where they exist (EXP66, EXP70) as a second reading.
6. **Multi-tray group (variant).** 2–4 liquid trays joined into one direct-wired (torus or full mesh) or switched group, so
   one model instance spans more chips; replay on DeepSeek-R1 and Qwen3 (AISim single-stage limits apply: memory
   `aisim_single_stage`).

## Fixed before running (03:47 PT)
**Calibration [model vs vendor spec]** (`model/packaging.py` on reference boxes): an 8 × 1.4 kW air box with host (DGX B300
class, 14 kW) comes out 11U at mid inputs (10.25–15U low–high) against 10U shipped; the liquid version 4U (Supermicro 4U
liquid HGX B300); a GB300 compute tray (4 × 1.4 kW, 6 kW) one 1U tray. Within one U: accepted.
**Rule (stage 1):** the packaging model *changes the answer* if any leader's four-workload score per four-year $ moves by more
than ±10 %, or its tokens per rack at fixed power (45 kW air or 135 kW liquid) cross 1.0× a rack of B300s in the same cooling
class (air: DGX B300 10U 14 kW; liquid: 4U 13.2 kW). Otherwise the 10U-box statements stand with the new heights stated.
**Expected:** HBM designs at 9–12 kW need about 7–8U air or 2–3U liquid of body (heat-bound), so a 45 kW air rack holds 3–4
boxes (power-bound, as today) and a 135 kW liquid rack 10–12; the per-$ score moves < 5 % (packaging replaces $5k mechanical
and ~$4.5k PSU/cooling with similar sums); per rack the chassis stays below the B300 because per-box tokens are 0.29–0.72×
and both sides are power-bound. CXL box (64 LPDDR5X devices of ~150 W): air possible, board-area-bound.
Designs: HBM3E 9-chip torus and 8-chip full mesh at 330 FLOP/byte, HBM4 9-chip torus (EXP69 leaders), GDDR7 via chiplets
(EXP69 refined best), EXP71's best CXL box (arm C inputs). Score v5.8 (drafts on both sides). Tool `tools/exp73_packaging.py`.

## Earlier draft notes
- Inputs with low / mid / high and sources from `docs/lit/N_packaging_space.md` ("Inputs to use").
- The decision rule. Proposal: the packaging model **changes the answer** if any leader's per-four-year-$ ratio against the
  B300 moves by more than ±10 %, or its tokens per rack at fixed power move across 1.0× the B300 rack; report height in U
  for every leader regardless.
- Check against real boxes: the model must put a DGX B300 at 8–10U at ~14 kW and a GB300 NVL72 compute tray at 1U with
  4 GPUs (within one tray) before it is applied to the chassis.
