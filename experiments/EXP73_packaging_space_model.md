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

## Stage 1 result (2026-12-15 03:47 PT) [model; `results/EXP73/stage1.json`, `tools/exp73_packaging.py`]
Heights, boxes per rack and tokens per rack against a rack of B300s in the same cooling class (mid inputs; low–high in
`stage1.json`). Per-rack = boxes × the design's tokens per box ÷ (B300 boxes × B300 tokens), geometric mean over the four
search workloads, drafts on both sides, B300 at its GPU-favourable reference.

| Design (chip power, box provisioned) | Air: height, boxes per 45 kW rack (B300: 10U, 3) | Air: tokens per rack ÷ B300 rack | Liquid: height, boxes per 135 kW rack (B300 4U: 8, space-bound) | Liquid: per rack ÷ B300 | Per four-year $ factor (mid) |
|---|---|---|---|---|---|
| HBM3E 9-chip torus, 330 (968 W, 12.8 kW) | 9U, 3 (power) | 0.41 | 3U, 9 (power) | 0.46 | 0.95 |
| HBM3E 8-chip mesh, 330 (967 W, 11.6 kW) | 8U, 3 | 0.33 | 3U, 10 | 0.41 | 0.95 |
| HBM4 9-chip torus (995 W, 14.0 kW) | 9U, 3 | 0.31 | 3U, 9 | 0.35 | 0.96 |
| GDDR7 via chiplets (1,020 W, 14.0 kW) | 9U, 3 | 0.35 | 3U, 9 | 0.39 | 0.96 |
| CXL near-memory box, EXP71 arm C (220 W, 10.9 kW) | 12U, 3 | 0.14 | 8U, 4 (space) | 0.07 | 0.92–0.96 |

1. **Height.** The board-area rule's "0.3U" becomes 8–9U air and 3U liquid for the HBM and GDDR7 leaders: about 1 kW
   packages fit 1.2 per U in air and 5 per 1U liquid tray, so package count binds at mid inputs and heat at high. In air the
   box is as tall as a DGX B300 and holds a little less power; the "10U box" assumption was close for air and 3× too tall for
   liquid. The CXL box is board-area-bound (12U air, 8U liquid).
2. **Per four-year $: −4 to −5 % at mid inputs** (packaging $14.7–15.8k replaces the evaluator's $9.0–9.7k mechanical and
   PSU/cooling allowance, plus 400 W per tray), within ±10 %: **does not change the answer by the rule.** Unfavourable corner
   (tray $12k, 1.0 kW/U air or 3.3 kW/U liquid, $500/kW): −16 to −24 %, but its $12k tray includes a host CPU that the
   evaluator already charges, so that corner double-counts; favourable corner 0 to +0.4 %.
3. **Per rack at fixed power: no design comes near a B300 rack** (0.31–0.46 for the HBM and GDDR7 leaders, best single
   workload 0.55–0.72 at favourable inputs; CXL box 0.07–0.14). Air racks are power-bound on both sides (3 boxes each), so
   per rack equals per box; liquid racks give the chassis 9–10 boxes against 8 space-bound 4U B300s, a 10–25 % lift.
4. Expectations: heights held (7–8U expected air, 8–9 found; 2–3U liquid, 3 found); per-$ move < 5 % held at mid; per
   rack below the B300 held; the CXL box was board-area-bound in liquid as expected and package-bound in air.
**Not yet reviewed.** Stage 2 (next session): GB300 NVL72 rack (EXP41 frontier), the multi-tray group variant, and the
switch second layer for the CXL box.

## After the fresh review (2026-12-15 03:52 PT; fresh Opus 5.5, `results/EXP73/review_2026-12-15.md`): stands with changes — this section replaces the stage-1 table
Applied and rerun (03:55): (1) heat and the air limit are sized on the provisioned power plus tray watts (package power
1,250–1,375 W for the HBM and GDDR7 leaders, above the 1,200 W mid air limit, so at mid they are **liquid-only**); (2) the
liquid rack gives 40 usable U at mid (the lit note's IT space), so 4U self-powered B300s fit 10 per 135 kW rack; air B300
reference is the 8U HGX B300; (3) calibration statements corrected (DGX B300 class 11U at mid against 10U shipped; a GB300
compute tray is 1U of body, 2U with the 1U front end the model adds; liquid reference package 1,100 W; high-corner kW per U
recalibrated to 1.3 air / 4.4 liquid so the reference boxes come out 10–11U and 4–5U); (4) double counting removed (liquid
tray cost excludes cold plates and power shelves, which sit in the $/kW; air PSU $/kW 210; tray watts exclude NICs, which
the host power already counts); (5) per-rack tokens per four-year $ including rack fixed cost added. Not modelled: the liquid
facility cooling premium (lit note C6).

| Design (package power provisioned) | Height, liquid (mid) | Boxes per 135 kW rack (B300 4U: 10) | Tokens per rack ÷ B300 rack | Tokens per rack per four-year $ ÷ B300 rack | Per four-year $ factor, mid (high corner) |
|---|---|---|---|---|---|
| HBM3E 9-chip torus, 330 (1,252 W) | 4U (packages) | 9 (power) | 0.37 | 0.85 | 0.95 (0.84) |
| HBM3E 8-chip mesh, 330 (1,250 W) | 4U | 10 | 0.33 | 0.76 | 0.95 (0.87) |
| HBM4 9-chip torus (1,370 W) | 4U | 9 | 0.28 | 0.55 | 0.96 (0.86) |
| GDDR7 via chiplets (1,375 W) | 4U | 9 | 0.31 | 0.70 | 0.95 (0.85) |
| CXL box, EXP71 arm C (309 W) | 8U (board, packages) | 5 (space) | 0.07 | 0.30 | 0.96 (0.88) |
Air is possible only at the favourable corner (1.4 kW limit): 9.25–11.25U, 3–4 boxes per 45 kW rack against four 8U B300s,
0.23–0.33× per rack. The CXL box can be air-cooled at mid: 14U, 2 per rack, 0.09×.

**Reading against the rule:** at mid inputs every leader's score per four-year $ moves −4 to −5 % (within ±10 %) and no
per-rack ratio comes near 1.0: **the packaging model does not change the answer at central inputs.** At the unfavourable
corner the move is −12 to −16 % (beyond ±10 %): there the answer worsens for the chassis; the cause is the corner's kW per U
and $500/kW cooling, not a double-counted host (the stage-1 explanation is withdrawn). The earlier "10–25 % lift in liquid
racks" is withdrawn: with consistent heat sizing and 40U racks the B300 fits 10 boxes and the chassis 9–10. Same-space
statements: **the HBM and GDDR7 leaders are 4U liquid boxes (not 0.3U, not 10U), and a rack of them gives 0.28–0.37× the
tokens of a B300 rack at the same power** [model]. Stage 2: GB300 NVL72 rack, multi-tray groups.

## Stage 2(a) preregistration (2026-12-15 03:57 PT, Claude Opus 5.5): racks of 4U liquid chassis against a GB300 NVL72 rack
Written before any stage-2 number was computed.
**Question.** At the NVL72's power (135 kW, one liquid rack), how do racks of the EXP73 leaders (4U liquid boxes, heights and
boxes per rack from `results/EXP73/stage1.json`, case `liquid|{low,mid,high}`) compare to one GB300 NVL72 rack, per rack and per
four-year $ including the rack's fixed cost?
**Method.** NVL72 tokens per workload on the same basis as the chassis's B300 reference (v5.8, drafts on both sides,
GPU-favourable): NVL72 rack = 72 × (B300 tokens per GPU in v5.8) × (GB300 ÷ B300 per GPU from EXP41, `results/EXP41/analysis.json`
`gpu`, measured on R1, modelled × R1 factor elsewhere). Primary uses EXP41's GPU-favourable floor (an NVL72 GPU at least a B300
GPU: Llama-70B); the unfloored ratio is the sensitivity. NVL72 four-year cost = price ($3.70 / 4.00 / 4.97M; rack included, no
CDU) + 135 kW (142 kW at high) × $6,297. Chassis rack four-year cost = boxes × (repriced box from stage 1 + kW × $6,297) + the
liquid rack's fixed cost (stage-1 inputs; the NVL72 price already holds its rack, so the chassis side pays rack, manifolds and
power shelves itself). Geometric mean over the four search workloads. Model reading only (no AISim traffic factor; EXP70's
replayed factor for the HBM3E torus is quoted beside it).
**Rule (same form as EXP41).** *Supports* at rack level if any leader's chassis rack ÷ NVL72 rack tokens per four-year $ ≥ 1.0 at
mid; *refuted* if < 0.9 at mid and < 1.0 at the GPU-unfavourable corner (NVL72 $4.97M, 142 kW, chassis favourable packaging
inputs); else in between. Tokens per rack: reported, no gate.
**Expected.** NVL72 ≈ B300 per four-year $ (EXP41: B300 ÷ NVL72 1.00 R1, 0.99 Qwen3, 1.15 Llama, 0.86 V3.2); NVL72 rack ≈ 0.9–1.2×
a rack of ten 4U B300s per workload, so chassis ÷ NVL72 per rack 0.25–0.4× tokens and 0.6–0.9× per four-year $: refuted or in
between, not supported.

## Stage 2(a) result (2026-12-15 03:58 PT) [model + measured; `results/EXP73/stage2_nvl72.json`, `tools/exp73_nvl72.py`]
NVL72 on the chassis's own basis: GB300 ÷ B300 per GPU (EXP41) 1.05 R1, 1.07 Qwen3, 0.91 Llama-70B (floored to 1.00, primary),
1.23 V3.2 128k; one NVL72 rack 450k tokens/s (geometric mean, drafts on both sides; EXP41's 291k was without drafts on Qwen3,
Llama and V3.2). Four-year cost: NVL72 $4.85M (mid, 135 kW); a 135 kW rack of chassis $2.2–2.6M (rack $25k included).

| Design (liquid, 4U) | Boxes, rack kW | Tokens per rack ÷ NVL72 | Per four-year $ ÷ NVL72: mid (chassis-unfav. … GPU-unfav.) | Per kW ÷ NVL72 | Per workload per four-year $ (R1, Qwen3, Llama, V3.2 128k) |
|---|---|---|---|---|---|
| HBM3E 9-chip torus, 330 | 9, 122 kW | 0.37 | **0.82** (0.68 … 1.05) | 0.41 | 0.72, 0.88, 1.07, 0.68 |
| HBM3E 8-chip mesh, 330 | 10, 123 kW | 0.34 | 0.73 (0.63 … 0.94) | 0.37 | 0.74, 0.95, 1.04, 0.39 |
| HBM4 9-chip torus | 9, 133 kW | 0.29 | 0.54 (0.45 … 0.68) | 0.29 | 0.66, 0.81, 0.95, 0.16 |
| GDDR7 via chiplets | 9, 133 kW | 0.32 | 0.68 (0.56 … 0.86) | 0.33 | 0.56, 0.69, 0.91, 0.59 |
| CXL box, EXP71 arm C | 5, 58 kW (space) | 0.07 | 0.29 (0.25 … 0.37) | 0.17 | 0.35, 0.39, 0.51, 0.11 |
Without the Llama floor the HBM3E torus is 0.84 at mid.

**Against the rule: in between** (best mid 0.82 < 0.9, but the GPU-unfavourable corner, NVL72 at $4.97M and 142 kW with the
chassis's favourable packaging, reaches 1.05 ≥ 1.0). Only the HBM3E torus crosses 1.0 at that corner, and only on Llama-70B at
mid. Per rack the chassis gives 0.29–0.37× the NVL72's tokens (0.07× CXL box): 2.7–3.5 chassis racks for one NVL72 rack.
Expected 0.25–0.4× per rack and 0.6–0.9× per four-year $ "refuted or in between": held. On the model reading, before AISim:
EXP69's replay put the torus at 0.81 (chat) / 0.87 (coding) on Qwen3 against its 0.93–0.95 model score; scaling by that ratio
(0.86–0.92) gives mid 0.70–0.76 and GPU-unfavourable 0.90–0.96, refuted [estimate].
**Review pending** (fresh Opus, `results/EXP73/review_stage2_2026-12-15.md`).

## Stage 2(a) after the fresh review (2026-12-15 03:59 PT; fresh Opus 5.5, `results/EXP73/review_stage2_2026-12-15.md`): stands with changes, applied (reporting only; numbers reproduced)
1. **The verdict sits on the refuted boundary.** In between by the preregistered rule (1.046 at the stacked corner), but EXP41's
   corner, whose form the rule copies, moved only the GPU side: with mid packaging the GPU-unfavourable corner is **0.993**, and
   with only the NVL72 high price at 135 kW **0.986**, both refuted. The stacked low corner also puts 11 boxes (144 kW) in a
   155 kW rack, above the NVL72's 142 kW. Only the HBM3E torus clears 1.0 at the stacked corner (mesh 0.94).
2. **Traffic reading corrected.** The 0.81 / 0.87 replay figures quoted above are superseded (EXP70 re-based them). On EXP70's
   bases the torus keeps 0.925 (chat, no drafts), 0.964 (coding, no drafts) or 0.99–1.03 (drafts on both sides) of its modelled
   Qwen3 ratio: mid 0.76–0.85, stacked corner 0.97–1.08 [model × sim; Qwen3-only factors applied to the four-workload mean].
   EXP41 made its traffic-corrected reading primary; this stage reports the model reading, which leans toward the chassis.
3. **Untested GPU-side risk:** EXP41's GB300 ÷ B300 ratios for Qwen3 and Llama come from layouts without drafts and are applied to
   v5.8's B300 with drafts; Llama's 1.07 at mid exists only because the floor holds GB300 at the B300's rate.
4. Tokens per rack (0.29–0.37×; 2.7–3.5 chassis racks per NVL72 rack) stand. Costs are charged alike on both sides (NVL72 price
   holds its rack and cooling content; the chassis pays $25k rack + $370/kW; neither pays a top-of-rack switch or CDU); the chassis
   at provisioned power and the NVL72 at typical favours the GPU (inherited from EXP41).
5. Code: four-workload assert in `gm()`; corner definitions, EXP70 factors and the torus traffic reading written to
   `stage2_nvl72.json`.
**Stage 2(a) reading: a rack of the best chassis gives 0.37× a GB300 NVL72 rack's tokens and 0.82× its tokens per four-year $ at
central inputs; in between by the rule only through the stacked corner (1.05), refuted with mid packaging (0.99). The chassis
does not match the NVL72 rack** [model + measured].

## Stage 2(b) part 1 preregistration (2026-12-15 04:03 PT, Claude Opus 5.5): multi-tray groups, model only
Written before any group was scored. Part 2 (AISim replay on DeepSeek-R1 and Qwen3) is a later session.
**Question.** If 2–4 liquid 4U boxes are wired into one direct fabric so one model instance spans 18–36 chips (the GB300 NVL72's
idea: a larger domain), does the chassis's score per four-year $ against the B300 rise enough to change any answer?
**Method.** Evaluator v5.8 with drafts on both sides (`tools/exp71_extras.physical(d, spec=True)`, as stage 1). A group of N boxes
gets N× the box envelope (`model.chassis.load_inputs` patched: `envelope.power_w` and `rack_units` × N), so the 14 kW per box
provisioning rule becomes 14·N kW per group. The direct fabric's own reach and loss rule (`model/fabric.py`: 0.22 m pitch, ≤ 2 m,
≤ 28 dB) is kept; stacked 4U trays are about as far apart as the board grid pitch, so it is used as is [estimate]. Designs: HBM3E
torus at 330 FLOP/byte, 64 lanes, at 9 (reference), 18, 27, 36 chips; HBM3E full mesh of 8 (fullmesh_groups) at 16, 24, 32 chips
(groups of 8 joined as `fullmesh_groups` defines). Per-$ ratios are per group against one B300 server (scale-free). Then
packaging: N × the stage-1 4U box (height and cost per box from `results/EXP73/stage1.json` liquid|mid), boxes per 135 kW rack
in whole groups, tokens per rack against the B300 rack and the NVL72 rack (stage-2(a) basis).
**Rule.** The multi-tray group *changes the answer* if any group's four-workload score per four-year $ beats the same design's
single box by > 10 % (then rack results are restated), or its NVL72-rack ratio per four-year $ reaches 1.0 at mid. Otherwise
the single-box statements stand.
**Expected.** Small gain: the 9-chip torus already holds R1 and Qwen3 at their reference batch; more chips add capacity for
V3.2 128k (capacity-bound) and DeepSeek-R1 batch, but collective hops grow (torus diameter) and per-$ is scale-free, so the
four-workload score moves −5 to +8 %; no change of answer.

## Stage 2(b) part 1 result (2026-12-15 04:04 PT) [model; `results/EXP73/stage2_groups.json`, `tools/exp73_groups.py`]
**Deviation found before reading the numbers:** with the envelope scaled by N, the evaluator still charged **one host** (CPU,
DRAM, NICs; $20k, 1.2 kW at mid) per group. A real multi-tray group carries a host per tray (a GB300 compute tray has two Grace
CPUs), so the primary charges N hosts; the one-host reading is kept as a sensitivity (it is EXP71's "shared front end" effect,
not a larger domain). Also: in `model/fabric.py` a `fullmesh_groups` instance must fit inside one clique of 8, so mesh "groups"
are N separate 8-chip instances sharing a box; only the torus groups put one instance across more chips.

| Design, N boxes (chips) | Score per four-year $ vs B300, N hosts (one host) | vs single box, N hosts | R1, Qwen3, Llama, V3.2 128k (N hosts) | Groups per 135 kW rack | NVL72 rack: tokens, per four-year $ |
|---|---|---|---|---|---|
| HBM3E torus ×1 (9) | 0.899 | – | 0.76, 0.95, 1.08, 0.84 | 9 | 0.375, 0.821 |
| torus ×2 (18, 3×6) | 0.837 (0.901) | −6.9 % | 0.67, 0.79, 1.10, 0.85 | 4 | 0.306, 0.763 |
| torus ×3 (27, 3×9) | 0.792 (0.875) | −11.9 % | 0.63, 0.70, 1.10, 0.80 | 3 | 0.324, 0.723 |
| torus ×4 (36, 6×6) | 0.843 (0.945) | −6.2 % | 0.63, 0.81, 1.10, 0.89 | 2 | 0.306, 0.769 |
| HBM3E mesh ×1 (8) | 0.806 | – | 0.79, 1.03, 1.06, 0.49 | 10 | 0.338, 0.733 |
| mesh ×2 / ×3 / ×4 (16 / 24 / 32) | 0.817 / 0.821 / 0.823 (0.887 / 0.918 / 0.934) | +1.4 / +1.9 / +2.1 % | ×4: 0.81, 1.05, 1.08, 0.50 | 5 / 3 / 2 | ×4: 0.271, 0.746 |

**Against the rule: does not change the answer.** No group beats its single box by more than 10 % with a host per tray (best
+2.1 %, mesh ×4, from sharing the box's fixed parts); the torus groups lose 6–12 %. No NVL72-rack ratio reaches 1.0 (best 0.82,
the single box). With one host per group the mesh ×4 gains 15.9 % (0.934): that is host sharing, already found by the EXP71
review (0.93–1.03 with a shared front end), not a gain from a larger domain.
**Why the larger torus loses** [model]: an instance laid out inside a 3×6 or 6×6 torus loses the wrap links a stand-alone 3×3
torus has (`_tile` sub-rectangles wrap only on a full axis), so R1 and Qwen3 collectives slow (R1 0.76 → 0.63–0.67); only the
capacity-bound V3.2 128k (+6 % at 36 chips) and Llama (+2 %) gain. Wiring N stand-alone 3×3 tori is just N single boxes, so the
best "group" is the single box. Whole groups per rack also strand power (2 groups of 51 kW in 135 kW).
Expected "−5 to +8 %, no change": held for the mesh, the torus came out lower (−6 to −12 %).
**Caveats.** Model only (part 2, AISim replay of an 18–36-chip instance on R1 and Qwen3, is not run; given part 1 it can only
confirm a loss, so it is deprioritised). The fabric reach rule is the board-grid rule (0.22 m pitch), used for stacked trays.
**Not yet reviewed.**

## Stage 2(b) part 1 after the fresh review (2026-12-15 04:06 PT; fresh Opus 5.5, `results/EXP73/review_stage2b_2026-12-15.md`): stands with changes — this replaces the table above
Applied and rerun: (1) the enclosure (`system.mechanical_usd`, $5k mid plus margin) is now charged per tray as the host is; the
"+1–2 % from sharing fixed parts" for the mesh was this slip. (2) The mesh rows are a bookkeeping control: `fullmesh_groups` has
no links between cliques (links = chips × 7 / 2), so N mesh boxes are N disconnected boxes; only the torus tests a larger domain.
(3) The torus mechanism is "mainly" the lost wrap links (a 3×3 replica keeps a wrap only on a full axis: the row wrap in 3×6 and
3×9, none in 6×6); width choice and the N-host cost also contribute.

| Design, N boxes (chips) | Score per four-year $ vs B300 (host and enclosure per box) | vs single box | R1, Qwen3, Llama, V3.2 128k | NVL72 rack per four-year $ |
|---|---|---|---|---|
| HBM3E torus ×1 / ×2 / ×3 / ×4 (9 / 18 / 27 / 36) | 0.899 / 0.827 / 0.779 / 0.827 | 0 / −8.1 / −13.4 / −8.0 % | ×4: 0.62, 0.80, 1.08, 0.88 | 0.821 / 0.754 / 0.711 / 0.755 |
| HBM3E mesh ×1–×4 (8–32) | 0.806 at every N | 0 % | 0.79, 1.03, 1.06, 0.49 | 0.733–0.731 |
One host and one enclosure per group (sensitivity): torus ×4 0.945, mesh ×4 0.934 (about +14–16 %): front-end sharing (EXP71), not a
domain gain. A fairer group the 2-D evaluator cannot represent, a 3×3×N torus that keeps each tray's wraps, is bounded by each
workload's best of the single box and torus ×4: +1.9 % before enclosure cost or narrower links (reviewer's bound).
**Reading: stacked-tray groups buy nothing per four-year $ in this model; the single 4U box stays the best unit, and the answer is
unchanged** [model, `results/EXP73/stage2_groups.json`]. Part 2 (AISim replay) is deprioritised.

## Addendum: basis fix for DeepSeek-V3.2 at 128k (preregistered 2026-12-15 23:36 PT, Claude Opus 5.5; deck review r41 G1)
**Problem (found by the deck lane's accuracy reviewer, verified there):** `tools/exp71_extras.physical()` applies the busiest-group
serving term (`E.serving_params`) to every workload, but the evaluator (`search/evaluator.score`, line ~693) applies it only up to
`TERM_MAX_ISL` = 32k tokens (EXP34: the term is fitted and validated only up to 32k). So every EXP73 number (stage 1, 2(a), 2(b)) and
EXP71's `physical` section charged DeepSeek-V3.2 at 128k a penalty that no other result carries; that is why one box reads 0.90 on the
packaging slides and 0.93 on the search slide.
**Fix:** `physical()` applies the term only where the evaluator does (`isl <= TERM_MAX_ISL`); a check asserts that its
per-four-year-$ ratios equal `E.score()` for the same design before packaging (within 0.1 %). Then rerun, unchanged otherwise:
`tools/exp73_packaging.py` (stage 1), `tools/exp73_nvl72.py` (2(a)), `tools/exp73_groups.py` (2(b)); EXP71's extras only if cheap.
**Expectation / rule:** only the V3.2 128k cell moves (up); four-workload scores rise ~1–4 % (one workload of four, geometric mean).
The verdicts change only if (a) the best rack reaches ≥ 0.90× the NVL72 rack per four-year $ (stated as "closer", still refuted
below 1.0), or (b) any EXP73 stage-2(a) corner crosses 1.0 (then the rack rule's "in between" reading must be re-read). Old outputs
kept in the session scratch copy and in git history (commit before this fix).

### Basis-fix result (written 23:36–23:38 PT, committed with the preregistration in 7f80600d) [model; reruns of `tools/exp73_packaging.py`, `exp73_nvl72.py`, `exp73_groups.py`, `exp71_extras.py`]
The fixed `physical()` now reproduces `E.score()` on every design (asserted in `exp73_packaging.py`; HBM3E torus 0.7606 / 0.9451 /
1.0833 / 0.9621 = evaluator). Only the V3.2 128k cell moved, but by much more than the 1–4 % expected: per four-year $ vs the B300,
V3.2 128k torus 0.84 → 0.96, full mesh 0.49 → 0.94, HBM4 torus 0.20 → 0.69, GDDR7 chiplets 0.73 → 0.83, CXL box 0.13 → 0.69 (the
busiest-group term at 128k was charging these designs most of their V3.2 throughput; at 128k a few long sequences fill each group).
- **Stage 1 (vs B300 racks, liquid, mid):** tokens per 135 kW rack ÷ a rack of liquid B300s: torus 0.365 → 0.377, mesh 0.329 → 0.388,
  HBM4 0.278 → 0.379, GDDR7 0.312 → 0.323, CXL box 0.071 → 0.106. **0.28–0.37× becomes 0.32–0.39×.** Heights unchanged.
- **Stage 2(a) (vs a GB300 NVL72 rack):** per four-year $ at mid: torus 0.82 → **0.85**, full mesh 0.73 → **0.86** (now the best),
  HBM4 0.54 → 0.73, GDDR7 0.68 → 0.70, CXL box 0.29 → 0.44; tokens per rack 0.37 → 0.39 (torus), 0.34 → 0.40 (mesh), 0.29 → 0.39
  (HBM4). Corners: torus stacked GPU-unfavourable 1.05 → 1.08, **with mid packaging 0.99 → 1.03, NVL72 high price only 0.99 → 1.02**;
  mesh 0.94 → 1.10 / 1.04 / 1.03; chassis-unfavourable torus 0.70, mesh 0.74.
- **Stage 2(b) (groups):** per-box hosts: torus groups 0.74–0.79× NVL72 (was 0.71–0.75), mesh 0.86 at every N (bookkeeping control);
  one shared host and enclosure per group: torus 0.83–0.90, **mesh 0.95–0.99× NVL72 per four-year $ (1.04–1.10× the B300)** — this is
  EXP71's host sharing, available to a single box too, and chassis-favourable (a GB300 tray carries its own host).
- **Against this addendum's rule:** (a) best rack at mid 0.86 < 0.90: not "closer" by the letter; (b) the stage-2(a) corners now cross
  1.0 with mid packaging and with the NVL72's high price alone, so the review's "refuted with mid packaging (0.99)" no longer holds:
  **in between by the rule on every corner reading; at central inputs a rack of the best chassis gives 0.39–0.40× an NVL72 rack's
  tokens and 0.85–0.86× its tokens per four-year $: it does not match the NVL72 rack.** Fresh review requested (below).

### Basis fix after the fresh review (2026-12-15 23:42 PT; `results/EXP73/review_basisfix_2026-12-15.md`, Opus, "stands with changes"; applied)
**This section replaces the result's mechanism sentence and verdict above; the stage-2(a) and stage-2(b) tables and readings
earlier in this note (0.82, 0.99 "refuted with mid packaging", 0.29–0.37×, groups 0.71–0.75) are superseded by the basis-fix values.**
1. Fix correct and complete: on all five leaders `physical()` equals `E.score()` to four decimals; no other tool that feeds the deck or
   report applies the term above 32k (others guard on `TERM_MAX_ISL` or run at ≤ 12.4k). The check in `exp73_packaging.py` now fails on
   a missing key instead of skipping.
2. **Mechanism (corrected):** at 128k the KV cache holds only about 12–20 sequences per attention group, so the term's 20-sequence floor
   per group (set at 8k) forced the full mesh (19.2 per group), HBM4 (12.6) and the CXL box (14.6) onto layouts with ½–⅐ of the batch;
   the torus cleared it by 0.1 sequence. The excess term alone costs 13–15 % on the 128k cell (43 % on the CXL box).
3. **Basis:** no term at 128k (the evaluator's basis) is the more defensible one: the B300 and NVL72 references never carry the term
   though the B300 also runs 8 attention groups of 31 sequences at 128k; V3.2 reads a fixed 2,048 latents. It leans slightly to the
   chassis: about −3 to −4 % on the 128k cell, −1 % on the four-workload mean if the trace excess transferred to both sides.
   **Sensitivity (excess on the chassis only, no floor):** −13 % on the cell, −3.5 % on the mean (CXL box −43 % / −13 %). No 128k
   replay evidence exists. Recorded in Decisions 15 Dec 23:45.
4. **Verdict (revised): in between by the rule, fragile.** At central inputs a rack of the best chassis gives 0.39–0.40× a GB300
   NVL72 rack's tokens and **0.85–0.86× its tokens per four-year $ (HBM3E torus 0.85, full mesh 0.86: a tie at model resolution; the
   mesh's modelled lead was not seen in AISim, EXP69/70)**. The mid-packaging and NVL72-high-price corners clear 1.0 by only 2–4 %
   (torus 1.03 / 1.02, mesh 1.04 / 1.03), and only on the 128k steady basis: 0.99–1.01 with the chassis-only excess, 0.95–1.06 on
   EXP70's traffic factors. Only the stacked corner (1.08–1.10) clears robustly. **The chassis does not match the NVL72 rack.**
5. Shared host per group (mesh 0.95–0.99× NVL72 for two to four trays, 0.99 at four; 1.04–1.10× B300) is a **chassis-favourable bound**: one host and one enclosure
   fronting up to 32 chips in four unconnected trays, below EXP71's floor of a real PCIe root per box; 0.92–0.96× NVL72 with the sensitivity.
   Primary stays the per-box host (0.86). Not "near parity".
6. Stage 1 vs B300 racks: tokens per 135 kW rack 0.32–0.39× a rack of liquid B300s (was 0.28–0.37×). Per-box groups: torus 0.86 /
   0.81 / 0.86 (N = 2 / 3 / 4) against the single box's 0.930 per four-year $ vs B300; mesh 0.949 at every N.
7. Process: the preregistration and the result were committed together (7f80600d), so the preregistration was not committed before
   the run; the rule was written before running, but that is not provable from git.

## Addendum 2: does the shared-front-end "about parity" route survive 4U packaging and replay? (preregistered 2026-12-15 ~23:45 PT, written just before the run and committed with the result at 23:47)
Deck request (r41 reader M3 / OPEN_ITEMS): EXP71's review put the HBM3E 9-chip torus at "about parity (0.93–1.03)" with no host in
the box (a real PCIe root, BlueField-3 class, plus ¼ of a shared front-end server: $11.3k, 460 W) at the 10U evaluator basis. EXP73
prices the host as the evaluator does (in-box), so that route was never put through packaging. **Method:** rerun stage 1 for the HBM3E
torus and full mesh with that host ($11.3k / 460 W at every scenario) and a 0.25U front-end share (instead of 1U), V3.2 128k on the
fixed basis; read per four-year $ vs the B300 box (evaluator score × packaging factor) and per 135 kW rack vs B300 racks; then the
lean-host B300 sensitivity (−$20k / −$37k four-year, ×0.93–0.96) and EXP70's Qwen3 traffic factors (torus: 0.925 / 0.964 no drafts,
0.99–1.03 with drafts) as multipliers. **Rule:** the route "survives as about parity" if the torus or mesh is ≥ 0.95 per four-year $
vs the standard B300 at 4U mid before traffic and ≥ 0.90 at the low end after traffic; "survives" (parity) if ≥ 1.0 at mid after
the traffic factor's central value; otherwise "does not survive packaging and replay". Ladder figure data written for the deck.

### Addendum 2 result (2026-12-15 23:47 PT; `results/EXP73/frontend_route.json`, `tools/exp73_frontend_route.py`; model × sim multipliers; no review)
| Per four-year $ ÷ HGX B300 (four workloads, drafts on both sides) | HBM3E 9-chip torus | HBM3E 8-chip full mesh |
|---|---|---|
| Search score, 10U, in-box host (evaluator) | 0.930 | 0.949 |
| 4U liquid packaging, in-box host | 0.885 | 0.898 |
| Shared front end (real root + ¼ server), 10U (reproduces EXP71 review's 1.003) | 1.003 | 1.031 |
| **Shared front end, 4U liquid (3.25U box)** | **0.951** | **0.971** |
| … × EXP70 Qwen3 traffic factor (no drafts 0.925–0.964; drafts 0.99–1.03) | 0.88–0.92; 0.94–0.98 | 0.90–0.94; 0.96–1.00 |
| … against a lean-host B300 (−$20k / −$37k) | 0.91 / 0.88 | 0.93 / 0.90 |
| Per 135 kW rack vs a rack of liquid B300s: tokens; per four-year $ | 0.42; 0.95 | 0.43; 0.97 |
**Against the rule:** before traffic both clear 0.95 (0.951 / 0.971), but after traffic the low ends are 0.879 / 0.898 < 0.90 and the
central with-drafts values 0.96 / 0.98 < 1.0. **The route does not survive packaging and replay as "about parity" by the letter
(narrowly: the full mesh misses the 0.90 floor by 0.002); it is 0.88–1.00× the B300 per four-year $ at 4U, 0.88–0.93 against a
lean-host B300.** The traffic factors are Qwen3-only (EXP70) applied to the four-workload mean, as in stage 2(a). The B300's
four-year cost ($513k) is the evaluator's. The mesh's modelled lead over the torus was not seen in AISim (EXP69/70).

Number check of the report text (15 Dec 23:53, `results/EXP73/numcheck_report_2026-12-16.md`): three stale neighbouring sentences fixed (groups lose 7–13 %; shared host 0.95–0.99 for two to four trays; the E71 paragraph now cites addendum 2).

### Round 6 rescaling (16 Dec 00:08 PT; Decisions 16 Dec 00:05; `results/EXP73/round6_readings.json`)
Every GPU-favourable number now uses the monotone B300 envelope (×0.983 on every four-workload score). NVL72 rack per four-year $:
torus 0.835, mesh 0.847 (central references 0.974 / 0.988); tokens per rack 0.38 / 0.39 (central 0.44 / 0.46); B300 racks
0.32–0.38× tokens. Corners: stacked 1.06–1.08; mid packaging 1.01 / 1.02; NVL72 high price alone 1.00 / 1.02 ("on the line").
Addendum 2 on this basis (figure `deck_figs/exp73_ladder.py`): search 0.91 → 4U 0.87 → shared front end 0.93 → traffic 0.86–0.96 →
lean-host B300 0.87–0.90; the route still does not survive.
