# EXP73: packaging and space model, rack results at fixed rack power (Kamil's direction 2, 13 Dec)

Status: **DRAFT design, 2026-12-15 03:45 PT (Claude Opus 5.5, research lane). Not yet preregistered: the inputs come from
`docs/lit/N_packaging_space.md` (sourcing pass started 03:37) and the decision rule below is fixed in the next session before
any score is computed.** Nothing has been run.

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

## To fix before running (next session)
- Inputs with low / mid / high and sources from `docs/lit/N_packaging_space.md` ("Inputs to use").
- The decision rule. Proposal: the packaging model **changes the answer** if any leader's per-four-year-$ ratio against the
  B300 moves by more than ±10 %, or its tokens per rack at fixed power move across 1.0× the B300 rack; report height in U
  for every leader regardless.
- Check against real boxes: the model must put a DGX B300 at 8–10U at ~14 kW and a GB300 NVL72 compute tray at 1U with
  4 GPUs (within one tray) before it is applied to the chassis.
