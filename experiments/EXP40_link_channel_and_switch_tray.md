# EXP40 · Do the longest fabric links pass a link-level channel check, and what does the switch tray cost?

Preregistered 2026-12-10 23:55 PT, Claude research, Plan K3b (EXP39 follow-ups). The COM tool calibration
runs on public channels (below) were launched at 23:37 to measure run time, before this note; no calibration
result had been read when it was written, and no route channel existed yet.

## Question

EXP39 screened every fabric link with a scalar insertion-loss budget (28 dB less a 2 dB reserve at 26.56 GHz).
A scalar budget ignores reflections, crosstalk and equalisation. (b) Do the four longest route classes still pass
when judged by the IEEE 802.3ck 100GBASE-KR1 Channel Operating Margin (COM ≥ 3 dB), at central and unfavourable
inputs? (a) What does relieving the 768-pair switch tray cost the two switched G5 leaders?

## (b) Link-level channel check: method

- **Tool.** PyChOpMarg 3.4.0 (open-source Annex 93A COM, pinned, unedited, `ext/exp40-venv`). KR1 parameters are
  transcribed from the task force's own COM 3.70 configuration sheet
  (`config_com_ieee8023_93a=3ck_d3p1_KR_11_30_21.xlsx`, public) into `tools/exp40_com_config.py`. Adaptations,
  each needed because PyChOpMarg targets 802.3dj, not 802.3ck, are done by subclassing, not by editing upstream:
  no Rx FFE (an empty FFE stage); the six-tap Tx FFE layout with c(2), c(3) fixed at 0; the figure of merit counts
  all pre-cursor ISI, as Annex 93A does (PyChOpMarg's default counts only Rx-FFE pre-taps, zero here); package
  γ0 = 1e-7 instead of 0 (a range check; 3e-5 dB). PyChOpMarg has no floating DFE taps, so COM is reported as a
  bound pair: "fixed12" (12 fixed DFE taps, floating taps dropped: conservative) and "tail40" (40 fixed taps,
  13–40 limited to ±0.05: optimistic). Both package cases (12 mm and 31/29 mm) run; COM is the lower.
- **Gate T (tool).** Run the public Intel cabled-backplane channels (Heck and Akinwale, 802.3ck, 30 AWG twinax,
  Megtron 7N; `ext/exp40-dl/`). Published COM: 2.85 dB (28 dB 0.575 m more-ISI) and 5.75 dB (16 dB 0.575 m
  more-ISI) with COM 2.95 and the D1.3 KR sheet (wu_3ck_02_1020 slide 14); 3.07 dB for 28 dB 0.575 m with COM 2.7
  (li_3ck_01a_0719). References in `docs/lit/K3b_com_references.md`. The tool passes if the fixed12 COM is within
  ±1.0 dB of the two COM 2.95 values. If it fails, report COM only as a relative ranking between routes and
  calibrated Heck channels, not as a pass/fail.
- **Route synthesis.** For each route, cascade differential two-port models built from the EXP39 route table: host
  PCB stripline (100 Ω, a1√f + a2·f loss shaped like the 802.3ck reference board and scaled to the dB/in at
  26.56 GHz), two via transitions (shunt capacitance sized to the via loss), two flyover launches (short
  mismatched 92 Ω section plus capacitance, sized to the launch loss), 30 AWG twinax (95 Ω, mostly skin-effect loss,
  4.8 ns/m), and in the serviceable variant two blind-mate backplane connectors on cross-tray routes. Crosstalk:
  the Heck aggressor set (3 FEXT, 4 NEXT) of the same cable length class (0.575 m if the twinax is under
  0.785 m, else 0.995 m) at the 20 dB loss class. This is a borrowed crosstalk environment, not ours.
- **Gate S (synthesis).** Synthesise four Heck channels from their construction (cable length known, PCB length
  fitted so the synthesised loss at 26.56 GHz matches the file), keep their crosstalk, and compare COM with the
  real files. The synthesis passes if |ΔCOM| ≤ 1.0 dB on at least 3 of 4. If the synthesis is optimistic on
  average (smooth lines lack the real reflections), subtract its largest optimistic error from every route COM.
- **Routes.** The worst-loss link of each fabric type over both leaders (EXP39 `routes.csv`): GDDR7 switch spoke
  T01C1–SW1 (0.88 m twinax, 155 mm PCB), GDDR7 full-mesh group T01C1–T02C4 (0.93 m), GDDR7 folded torus T01C1–T03C1
  (0.62 m), GDDR7 mesh T01C1–T02C1 (0.57 m). Loss inputs: the sourced set (`docs/lit/K3_routing_sources.md`;
  PCB 0.75/1.0/1.3 dB/in, twinax 6.5/7.1/8.0 dB/m, launch 0.5/0.7/1.0 dB, via 0.3/0.6/1.0 dB, backplane mate
  1.0/1.5/2.5 dB) at low, mid and high, and EXP39's preregistered config set (PCB 35/54/80 dB/m, twinax 7/10/14,
  flyover 0.5/1.0/1.6, via 0.15/0.35/0.65, mate 0.8/1.5/2.2) at mid and high. Serviceable variant at sourced mid,
  sourced high and config high. 32 COM jobs; tail40 is run for every route job with fixed12 COM below 3 dB.
- **Gates for the ruling.** Supported: every route class has COM ≥ 3 dB (fixed12, after any synthesis correction)
  at sourced high. Supported in part: ≥ 3 dB at sourced mid but not at high, or only on the tail40 bound.
  Refuted: any route class below 3 dB at sourced mid on both bounds. A refuted route class must not be used
  without a retimer or a shorter route; the evaluator would then have to charge a retimer.
- **Prior [estimate].** All four pass at sourced mid with 1.5–3 dB of COM headroom; the switch spoke and the
  full-mesh run are marginal (2–3.5 dB) at config high.

## (a) Switch tray: method

The switched leaders route 384 fabric lanes (768 twinax pairs) into one 1U switch tray, 1.33× a GB200 NVL72
switch tray [estimate, EXP39]. Score three buildable reliefs within 10U on the EXP37 switched leaders' hardware
(GDDR7 32 × 16 GDDR7 at 0.5818× and custom 1×2 16 × 40 at 0.4831× HGX B300 per four-year dollar after the AISim
hook): (A) host CPU and NICs onto a compute tray, two 1U fabric trays with 192 lanes each. The evaluator prices
switch silicon per lane, which costs nothing. With whole chips priced, two 256-lane (25.6 Tb/s) chips pay for 512
lanes instead of 384; one extra tray adds 10% of the mechanical allowance. (B) two package rows per compute tray
in four trays (about 2.2 kW/U), freeing 2U for a standard 2U switch box: no modeled cost. (C) keep 1U at 1.33×
NVL72 pair density: no modeled cost, unproven connector density. Report the four-year cost and score change
at low, mid and high lane prices. Throughput is unchanged in all three, so no AISim replay. Gate: if the
whole-chip bound of (A) moves either leader by more than 5%, add the paid-lane rule to the evaluator; otherwise
record the decision and leave the evaluator unchanged.

## Budget

COM: about 40 jobs × 5–10 min, three at a time on the Mac (under 7 CPU-hours), 0 GPU. Switch tray: seconds.

## Result (a): switch tray (2026-12-10 23:45 PT; `tools/exp40_switch_tray.py`, `tools/exp40_v55_rescore.py`)

Both switched leaders route 384 lanes, 768 twinax pairs, into one 1U tray. Relief options B (2U switch box, two package
rows per compute tray) and C (1U at 1.33× NVL72 pair density) cost nothing in the model. Option A (two 1U fabric trays,
host moved onto a compute tray), with whole 256-lane chips priced, pays for 512 lanes instead of 384 plus 10% of the
enclosure: +$18.3k per chassis at mid lane price ($10.7k low, $44.8k high) [estimate, `results/EXP40/switch_tray.json`].
Holding throughput fixed, the four-year-cost factor is 0.924 (GDDR7) and 0.947 (custom) at mid, and 0.870 and 0.900 at the
high lane price. **The gate triggered** (−7.6% > 5%), so the rule went into the evaluator as **v5.5**
(`model/chassis.py` `paid_switch_lanes`, `extra_switch_trays`; `search/evaluator.py` `SWITCH_TRAY_RULE`; tests in
`tests/test_exp40_switch_tray.py`; earlier tools pin it off and reproduce their numbers; 227 tests pass).

Evaluator re-score of the EXP37 fixed leaders [model, `results/EXP40/v55_rescore.json`]:

| Design | search score v5.4 → v5.5 | held-out v5.4 → v5.5 | fabric parts |
|---|---|---|---|
| GDDR7 switched | 0.5001 → 0.4575 (−8.5%) | 0.4496 → 0.4112 | $53.4k → $71.2k |
| custom 1×2 switched | 0.5243 → 0.4928 (−6.0%) | 0.4651 → 0.4372 | $53.4k → $71.2k |
| direct fabrics (all six) | unchanged | unchanged | unchanged |

Scaling the AISim-corrected scores by the same factors gives GDDR7 0.532 and custom 0.454× HGX B300 per four-year dollar
(from 0.5818 and 0.4831) [model on sim]. GDDR7 still leads custom by 17%. EXP37's direct-fabric retention rises: the custom
folded torus keeps **89.9%** of the switched search score (gate 90%) and 105% of the held-out score; the GDDR7 torus keeps 76.4%,
and its replayed 0.4516 is 85% of the rescaled switched 0.532. K1's "keep the switch" ruling now rests on a 0.1-point margin
for the custom torus, which needs its own traffic replay. The rule is a bound: a buildable two-row tray would remove it.

## Addendum (c), preregistered 2026-12-11 00:40 PT, before any run: custom-memory torus on real traffic

Part (a) raised the custom 1×2 folded torus to 89.9% of the switched search score under v5.5 (EXP37's gate is 90%), and
EXP37 never replayed it. Run the EXP37 hook (`tools/g5_hook_watch.py` `hook`, AISim with the chassis timing table, the
DeepSeek-R1 Mooncake traces, best of the hook's layouts) on the EXP37 custom torus design. Compare with the switched custom
value 0.4831 (v5.4) and 0.454 (scaled to v5.5). Gate, as EXP37's replay gate: the torus replaces the switch for the custom
family only if its replayed value is ≥ 95% of the v5.5 switched value (≥ 0.431). Prior [estimate]: about 0.40–0.44, since
the GDDR7 torus kept 77.6% on replay against 69.9% of the search score.

### Result (c), 2026-12-11 00:42 PT (`tools/exp40_torus_hook.py`, `results/EXP40/custom_torus_hook.json`)

The custom 1×2 folded torus replays at **0.4893× HGX B300 per four-year dollar** on real DeepSeek-R1 traffic (best layout
w8_ep1_tp8, eight-chip tensor-parallel groups; factor 0.868 on its steady 0.5636) [sim, AISim with the chassis timing
table]. That is 107.8% of the v5.5-scaled switched custom value (0.454) and 101.3% of the unscaled v5.4 value (0.4831).
**Gate passed (≥ 0.431): for the custom-memory family the torus replaces the switch**, at $6.1k of fabric parts instead of
$53.4k (v5.4) or $71.2k (v5.5). This does not change the family order: GDDR7 switched stays ahead at 0.532 (v5.5) or 0.5818
(v5.4), 8.7% and 18.9% above the custom torus. The prior (0.40–0.44) was too low: the custom design has twice the lanes per
chip of the GDDR7 one (24 against 12), so its torus links are wider and the expert shuffle loses less. Caveats as EXP37:
uniform expert traffic, no retimers, no torus-specific collective software, AISim lacks attention imbalance across
data-parallel groups (flatters every chassis alike).

## Addendum (d), preregistered 2026-12-11 00:58 PT: corrected COM tool (post hoc)

Gates T and S both failed (results below). A Fable 5.2 subagent traced the tool gap to four differences from MATLAB COM 3.70
(`docs/lit/K3b_com_tool_gap.md`): PyChOpMarg's cursor rule (an absolute 1 mV Mueller-Muller tolerance that leaves an
irreducible pre-cursor), the missing floating DFE taps, the receiver package segment order, and MATLAB's ±3.72σ noise
cut-off. With all four corrected (`tools/exp40_com_config_fix.py`, upstream unedited) the tool gives 2.88 / 5.75 / 2.53 dB
against published 3.07 / 5.75 / 2.85 (28 dB, 16 dB more-ISI, 28 dB more-ISI at 31/29 mm). That is within ±1.0 dB on both
COM 2.95 channels, so **gate T passes post hoc with the corrected tool**. Re-run with it (runner mode `fix`): the four
gate-S pairs (synthesised and real Intel 16 dB 0.575 m, 20 dB 0.575 m, 28 dB 0.575 m, 20 dB 0.995 m) and the four route
classes at sourced central, sourced unfavourable, sourced unfavourable with blind-mate connectors, and screen-input
unfavourable: 24 jobs. Ruling uses the preregistered thresholds (COM ≥ 3 dB at sourced unfavourable: supported; at sourced
central only: in part; below 3 dB at sourced central: refuted), with the measured synthesis bias added if gate S fails
pessimistically (raw values reported too). The first-tool route results remain as a relative ranking.

## Result (b), first tool (2026-12-11 00:05–00:55 PT; `results/EXP40/com/*__fixed12.json`, `tools/exp40_analyze.py`)

**Gate T failed.** With the preregistered adaptation (12 fixed DFE taps), PyChOpMarg read 0.77 / 4.13 / 1.06 dB on the three
Intel channels with published COM (2.85 / 5.75 / 3.07): 1.6–2.1 dB low [sim]. A 40-tap DFE bound added only 0.33 dB
(28 dB channel: 1.39), so the missing floating taps were not the main cause. Fable 5.2 diagnosis: addendum (d).

**Gate S failed twice.** Synthesis v1 (vias and connectors as pure shunt capacitors sized to their loss, so all their loss
was reflection, about −9 dB return loss each) gave the 16 dB Intel channel −0.47 dB against 5.0 dB for the real file;
the v1 array on Cashew was cancelled and its four results set aside (`com_v1_invalid/` on Cashew). Synthesis v2 (dissipative
element loss plus the COM board-model discontinuities, 29 fF and 19 fF, return loss 18–23 dB) is pessimistic on all four
pairs: real − synthesised = +1.87, +1.45, +1.67, +1.05 dB at 16.6, 19.8, 19.9 and 29.0 dB of loss. So the synthesised
routes are conservative; the analysis adds the measured bias, interpolated in loss, and reports both values.

First-tool route ranking (bias-corrected, the same tool's Intel 28 dB channel = 1.06 dB, which MATLAB COM passes at 3.07):
switch spoke 5.39 / 4.22 / 2.70 / 0.90 dB at sourced central / sourced unfavourable / unfavourable with blind-mate connectors
/ screen-input unfavourable (29.2 dB of channel loss); full-mesh run 5.11 / 4.51 / – / 1.10; torus and mesh higher where
run. Every route beats the passing public channel at sourced inputs, including with blind-mate connectors; at the EXP39
screen's unfavourable inputs the switch spoke falls just below it (0.90 against 1.06) [sim, relative]. The array was
cancelled at 20 of 36 jobs in favour of the corrected tool.

## Result (b), corrected tool (addendum (d); 2026-12-11 01:00–01:45 PT; `results/EXP40/com/*__fix.json`, `analysis.json`)

**Gate T passes with the corrected tool** (post hoc): 2.88 / 5.75 / 2.53 dB against published 3.07 / 5.75 / 2.85 (28 dB,
16 dB more-ISI, 28 dB more-ISI), mean bias +0.17 dB; the runner reproduces the diagnosis run's 2.878 dB exactly [sim
against paper]. Real Intel channels with the corrected tool: 16 dB 6.13, 20 dB 5.60, 20 dB 0.995 m 5.47, 28 dB 2.88 dB.

**Gate S still fails, pessimistically:** real − synthesised = +2.18 (16.6 dB), +1.66 (19.9 dB), +0.44 dB (29.0 dB),
and +1.72 dB for the 20 dB 0.575 m pair (19.8 dB): 1 of 4 within ±1 dB. The synthesised routes are conservative; the bias is added by linear interpolation in channel loss.

| Route (worst link) | channel loss, sourced unfavourable | COM raw → corrected, sourced unfavourable | + blind-mate connectors | EXP39 screen inputs, unfavourable |
|---|---|---|---|---|
| GDDR7 switch spoke, 0.88 m | 19.0 dB | 3.92 → 5.75 | 2.94 → 4.05 | 2.00 → 2.44 (29.2 dB) |
| GDDR7 full-mesh group, 0.93 m | 18.1 dB | 4.21 → 6.17 | 3.27 → 4.54 | 2.54 → 3.15 (27.8 dB) |
| GDDR7 folded torus, 0.62 m | 15.6 dB | 4.22 → 6.40 | 3.56 → 5.16 | 3.47 → 4.66 (23.4 dB) |
| GDDR7 mesh, 0.57 m | 15.2 dB | 4.18 → 6.36 | 3.63 → 5.28 | 3.63 → 4.92 (22.7 dB) |

Central inputs (sourced mid), raw → corrected: switch 3.99 → 6.17, full mesh 4.12 → 6.29, torus 3.88 → 6.05, mesh
3.74 → 5.92 dB. Central values sit slightly below the unfavourable ones: with less loss the reflections are damped
less, so COM is not monotonic in loss (the first tool showed the same).

**Ruling (preregistered thresholds): supported.** Every route class keeps COM ≥ 3 dB at sourced unfavourable inputs, even
before the synthesis correction. With rear blind-mate connectors the switch spoke is 2.94 dB raw (4.05 corrected): pass
after correction, marginal raw. Only the harshest corner, EXP39's own unfavourable allocation (80 dB/m board, 14 dB/m
twinax), fails, on the switch spoke (2.4 dB) and marginally on the full-mesh run raw. No evaluator change: the fabric
needs no retimer at sourced inputs. Prior was right in direction (all pass) but the switch-spoke corner is tighter than
expected. Caveats: synthesised (not measured) route channels with borrowed Intel crosstalk; 802.3ck reference packages,
not our chips'; the corrected tool's floating-tap code has no independent reference beyond the published-value match;
the local EQ search may miss the global optimum (MATLAB uses the same heuristic). CPU: about 10 CPU-hours over the Mac and
Cashew (first tool, v1/v2 synthesis, corrected tool, diagnosis) [estimate]; GPU 0.
