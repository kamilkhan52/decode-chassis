# EXP69 stage 0: independent adversarial review

Written 2026-12-13 01:48 PT by a fresh reviewer agent (Claude Fable 5.2), read-only. Scratch scripts:
`/private/tmp/claude-501/-Users-kamil-decode-chassis/c4d0fdbd-8dcb-46e7-874c-62c610741f2d/scratchpad/review69/`
(`a.py` reproduction, `b.py` full-mesh sensitivities, `g.py` stage-2 gate, `x.py` v5.7 over the extension grid and spot checks,
`f.py` fine compute-per-byte sweep, `r.py` references). About 1.5 CPU-minutes, single process. All numbers below are [model],
`search/evaluator.py` with `enable_spec()` at commit 51cbc4a2, unless marked otherwise.

**Verdict: stands with changes.** The v5.8 objective is implemented correctly and is symmetric or GPU-favourable; the two
headline scores reproduce exactly. What does not stand as written: (1) 0.929 is not the best design of the stage-0 space, only
of a coarse compute-per-byte grid (a 380 FLOP/byte variant of the same design scores 0.971), which also makes the search's
Test 1 baseline too easy; (2) the stage-2 gate's conclusion does not follow from its own numbers; (3) three table entries are
wrong or taken over a different population; (4) the full mesh's lead over the torus at the grid points (+1.5 %) is inside the
uncertainty of two inputs it has never been checked against at 63 lanes per chip.

## Blockers

None for the stage-0 numbers themselves. Finding M1 must be handled before Test 1 of stage 1 is judged.

## Major

### M1. The stage-0 "best" is a grid artefact in compute per byte; Test 1's baseline is too weak
The extension grid steps compute per byte 300 → 400 (`tools/exp69_grid.py` line 56). Between them the leader keeps improving
until the per-package power rule (1,400 W at unfavourable energy inputs) stops it:

| HBM3E, 8 chips × 8 stacks of 24 GB, full mesh, 64 lanes, two logic dies | score | R1 | Qwen3 | Llama | V3.2 128k | provisioned kW | still feasible at unfavourable inputs |
|---|---|---|---|---|---|---|---|
| 300 FLOP/byte (the reported leader) | 0.9288 | 0.746 | 1.027 | 1.043 | 0.931 | 10.96 | yes |
| 320 | 0.9426 | 0.778 | 1.026 | 1.057 | 0.936 | 11.35 | yes |
| 350 | 0.9590 | 0.823 | 1.021 | 1.072 | 0.940 | 11.94 | no |
| 380 | 0.9710 | 0.863 | 1.013 | 1.082 | 0.940 | 12.53 | no |
| 390 | infeasible (package 1,404 W > 1,400 W) | | | | | | |

The same holds elsewhere: HBM3E 9-chip torus 0.9154 (300) → 0.9304 (330) → 0.9376 (350); HBM4 full mesh 0.807 (200) → 0.8177
(210), infeasible at 220 (package power).

Consequences:
- "The best design scores 0.929" should read "the best grid point"; the best design in the same language is at least 0.971
  (HBM3E) and 0.818 (HBM4), and it sits on the 1,400 W package bound (the exploit screen's "at a bound" case; 1,400 W is the
  envelope's high value, and from 340 FLOP/byte up the design is no longer feasible with every technology input unfavourable).
- Test 1 ("a family's best ≥ 1.03× its stage-0 grid best") would be passed for HBM3E by changing one number from 300 to 360
  (0.9635 = 1.037×). That is a finer grid, not search value.
- **Change:** rerun a fine plain grid in compute per byte (steps of 10–25) around each family's best before judging Test 1,
  and judge the search against that refined baseline (HBM3E ≥ 0.971, HBM4 ≥ 0.818). Record it as an amendment. Report the
  leader with its package power (1,182 W at 300; 1,305 W at 350) and the `feasible_unfavourable` flag.
- The full mesh's lead over the torus grows at the refined points (0.971 against 0.9376 for the torus at 350 FLOP/byte, the highest torus point I scored; its own optimum is probably 0.94–0.95 [estimate]), which helps claim 2;
  see M3 for what it still rests on.

### M2. The stage-2 gate: numbers roughly right, conclusion does not follow, and it was not tested on the leaders it applies to
No script or output file for the gate exists in the repository; I reproduced it by raising `b["device"]["cap"]` at no cost
(`g.py`).

| Free capacity | HBM3E torus seed (0.9154) | HBM3E full-mesh leader (0.9288) | HBM4 full-mesh leader (0.807) |
|---|---|---|---|
| +25 % | +5.1 % (Llama +2.6 %, 128k +18.7 %) | +5.3 % | +8.8 % |
| +50 % | +8.1 % | +8.6 % | +14.1 % |
| +100 % | +12.0 % → 1.025 | +12.7 % → 1.046 | +19.6 % → 0.966 |
| unlimited (×4 and above) | +12.0 % | +13.6 % → 1.055 | +30.4 % → 1.052 |

- The note's "+11 % at most" and "+7 % at +50 %" omit Llama's +2.6 %; the torus values are +12.0 % and +8.1 %. Small.
- The gate was run on the torus seed only. For the new leader the bound is +13.6 %, and for HBM4 it is +30 % (Qwen3 +19 %,
  Llama +14 %, 128k +114 %). The sentence "at most +11 %" is not true of the HBM4 family.
- Is free capacity a valid upper bound for a second KV memory? For the dense-attention models yes (the added capacity is read
  at HBM speed, which no second memory matches; a free second memory at 0.3–1 TB/s per chip that holds all KV scores far below
  the base design). For the sparse-attention 128k workload a slow second memory with the latent rows reaches the same bound
  (free pool, 0.3 TB/s per chip, placement "latent": V3.2 ratio 0.93 → 1.45). So the bound is reachable on exactly the
  workload that carries it.
- The conclusion "a second KV memory would have to be nearly free to matter; stage 2 is dropped" does not follow. +12–14 % is
  four times the gain the note expects from the whole of stage 1 in the HBM families (≤ +3 %), and it takes the HBM3E leader
  across 1.0, the project's headline threshold. At the four-year cost of about $204k, +5.3 % for the first +25 % (384 GB) is
  worth about $10.8k, that is about $28 per GB [estimate from the model's own numbers]; the inputs price commodity DRAM at
  $17–24 per GB (`data/chassis_inputs_v3.yaml`, `usd_per_gb`), so DRAM is near break-even before interfaces and margin, and
  NAND (the project's own stated hypothesis, and already modelled as `kv_tier` in `model/chassis.py` for exactly the latent
  rows of V3.2) is an order of magnitude cheaper per GB [estimate]. The gate never priced either option.
- The preregistered trigger ("leaders limited by KV capacity on at least two of the four workloads") **is met**: Llama and
  V3.2-128k are `kv_limited` on both HBM3E leaders, and Qwen3 too on the HBM4 leader. Stage 2 was dropped on a different,
  post-hoc criterion.
- **Change:** replace "stage 2 is dropped" with "stage 2 is deferred: the trigger is met; the free-capacity bound is +12–14 %
  (HBM3E) and +30 % (HBM4), almost all on the 128k sparse-attention workload; a priced check (HBM + NAND latent tier, HBM +
  LPDDR5X) decides". Commit the gate script and its output.

### M3. The full-mesh lead over the torus (+1.5 % at the grid points) is within two unvalidated inputs
Reproduced: full mesh 0.9288 / 0.807; cost parts against the 9-chip torus seed (HBM3E): chips $26.1k vs $29.3k, memory $55.5k
vs $62.5k, fabric $8,064 vs $9,216, power and cooling $3.8k vs $4.2k; price $134.8k vs $148.2k; provisioned 10.96 vs 12.15 kW.
Layouts: R1 width 8 expert-parallel, batch 383; Qwen3 width 8, depth 2, batch 829, communication 12.0 ms of a 56 ms step;
Llama 8 single-chip replicas (no fabric used), KV-limited; V3.2 width 8, KV-limited. The gain is real within the model: at
equal chip count the full mesh beats the torus by 7.5 % (8-chip torus 0.8644) because every pair has its own link (shuffle
bandwidth 7 × 9 lanes against the torus's congested centre edges), and 8 chips form expert groups of 8.

What it is not charged for:
- **Cable price by length.** `model/chassis.py` line 177 charges every direct lane-link the same $32
  (`copper_usd_per_lane_link`), whether 0.22 m (torus neighbour), 0.44 m (torus wrap) or 0.90 m (`clique_max_route_m`, every
  full-mesh link). The full mesh therefore pays *less* for cables than the torus (252 lane-links against 288). If only the
  full mesh's cables cost 1.5× per lane-link, it scores 0.9084, below the torus's 0.9154 (break-even about 1.33×; HBM4 about
  1.6×). Length-proportional pricing would be 2–4×.
- **Shuffle with no path diversity.** `fabric._collective` gives the full mesh (width − 1) links at full rate under perfectly
  uniform pairwise traffic. A 10 % derate gives 0.9164 (level with the torus) and Qwen3 0.996; 20 % gives 0.9016. The torus
  formula carries a congestion term; the full mesh has none.
- **Channel and routing evidence.** Amendment 1 says the seeds are "inside the lane and reach rules that EXP43's review
  checked for 64-lane direct fabrics (finding 6)". Finding 6 checked the 9-chip torus (0.66 m wrap, pairs per tray). The
  full-mesh evidence is EXP39/EXP40's GDDR7 groups with one lane per link and 12 lanes per chip (0.91–0.93 m, COM 4.21 dB raw
  at sourced mid, 2.54 → 3.15 dB at the config-high inputs, 72 of 112 links failing the loss screen at unfavourable inputs).
  Nobody has routed 28 bundles of 9 lanes among 8 liquid-cooled packages of about 1.2 kW. The pair count itself is not
  binding (2 chips × 63 lanes × 2 = 252 pairs per tray against 576) [estimate].
- **Lane bound.** The score rises monotonically with lanes up to the cap of 64 (49 lanes 0.912, 56 lanes 0.922, 63–64 lanes
  0.929; torus the same shape). Both leaders sit on the `serdes_lanes` limit, and 9 lanes per link is not a standard cable
  width (8 per link, 56 lanes: 0.922, +0.7 % over the torus).

Checked and fine: 63 of 64 lanes are powered and 64 are paid in die area and edge; link power is counted at both ends; hop
latency is immaterial (0.5–5 µs per hop moves the score by ≤ 1.4 %); loss 17 dB is inside the 28 dB rule; the lead holds at
low and high prices (1.145 vs 1.126; 0.770 vs 0.760) and at every held-out acceptance pair.

- **Change:** state the full-mesh result as "+1.5 % at the grid point, +3–4 % at the refined points, conditional on equal cable
  price per lane at 0.9 m and ideal pairwise shuffle; reverses at 1.33× cable price or a 10 % shuffle derate (grid point)".
  Add a length term to the direct-cable price (or price the full mesh at the high value) and correct Amendment 1's sentence
  about finding 6. Rank the family as "HBM3E, 8–9 chips, direct fabric" until then.

### M4. "Best without drafts (v5.7)" is taken over a smaller population than "best with drafts"
The v5.7 column uses only the old grid (`known`); the v5.8 column uses `known` plus `ext`. Scoring the top extension designs
under v5.7 (`x.py`): HBM4, 8 chips × 7 stacks, 150 FLOP/byte, full mesh, two logic dies scores **1.012** under v5.7 (0.776
under v5.8), above the table's 0.984. HBM3E's v5.7 best is unchanged (full mesh 0.9088 < 0.909). The order reversal (P1) is
unaffected and in fact larger, but "HBM4 led 0.984 to 0.909 without drafts" should be "1.012 to 0.909" over the same
population, and a v5.7 design above 1.0 exists that no earlier note reports.
- **Change:** fill the v5.7 column over the union (score `ext` feasible designs under v5.7), or label the column "old grid only".

## Minor

- **m1. "+4.6 % (HBM4) over the best torus" is against the old-grid torus.** The best HBM4 torus is in the extension grid:
  9 × 6 stacks, 200 FLOP/byte, two logic dies, 0.7887. The gain is +2.3 %, not +4.6 %.
- **m2. Custom row.** The v5.7 best custom design (0.4597, 16 chips, 300 FLOP/byte) scores 0.453 under v5.8, not 0.456; 0.4558
  is a different design (12 chips, 400 FLOP/byte; v5.7 0.432). "Dense dies gain 9–32 %, the fast die loses 1–4 %" is not what
  the per-design changes in `grid_custom.jsonl` show (120 GB/s die: −10 % to +11 %, median +0.5 %; 51.2 GB/s dies: median
  +27–31 %); say which designs the ranges refer to.
- **m3. Counts.** `ext` had 87,702 designs; 41,875 scored (40,314 priority + 1,561); 45,827 were not scored, not "47k".
- **m4. "One change" understates the Llama reference.** The v5.7 Llama reference is 25,529 tok/s (current fit × 1.546); the
  v5.8 no-draft floor is 29,985 (best of EXP52's three fits) and with drafts 57,019. So v5.7 → v5.8 for Llama is drafts plus
  EXP52's refit (+17.5 % on the GPU side), while the chassis keeps the 53 µs per-layer setting. GPU-favourable; say so in
  the "same design" column's caption.
- **m5. Unscored part of `ext`.** I scored 217 of the low-lane designs around the leaders (switch, torus, 2-D mesh; 16 and 32
  lanes; 8–12 chips): best 0.835 (HBM3E torus, 32 lanes) and 0.705 (HBM4). With the monotonic lane sweep, the unscored part
  cannot contain the leader. Off-grid switch designs at 20–48 lanes: best 0.771. The cut is harmless.
- **m6. Acceptance sensitivity of "Qwen3 1.03".** With α 0.5 / 0.6 / 0.7 / 0.8 on both sides the leader's Qwen3 ratio is
  1.096 / 1.027 / 0.982 / 1.015: "at parity or slightly ahead" holds at the central value and not at 0.7. Llama: 1.047 /
  1.043 / 1.023 at 0.6 / 0.708 / 0.8.
- **m7. Ranking invariance** is correct as stated (a constant per-workload multiplier on a reference cancels in any ratio of
  two scores). It does not cover acceptance, memory efficiency, the absolute thresholds (Test 2's 1.0), or a zero ratio; the
  note does not claim it does, but the deck sentence should keep the qualifier "for a fixed acceptance".
- **m8.** The leader's R1 ratio (0.75) is the weakest and the only measured reference; without the busiest-group term the
  leader would score 0.994 (R1 0.91, Qwen3 1.10). The headline should name R1 beside the two parity workloads.

## Checked and found correct

- **A, objective.** `_ratio` gives the chassis depths 0–3 at `SPEC_ALPHA[model]` through the same `step_time(..., draft=d)`
  code the B300 reference uses (`best_at_target`, depths 0–3, same α); the draft cost model is one function for both sides.
  DeepSeek workloads are unchanged (identical ratios with and without `enable_spec`). The busiest-group term is still
  applied to the chassis with drafts (`serving_params` in `score`, `group_extra` inside `t()` in `model/chassis.py` line 392;
  switching it off raises R1 0.746 → 0.912 and Qwen3 1.027 → 1.103); the B300 gets no such term. `E.OSL` is read at call
  time in both `ev_layout` and `spec_key`, so the held-out lengths pick the matching reference. A missing key raises and
  scores 0. `tests/test_v58_spec_objective.py` and `tests/test_fabric.py` pass (11 tests).
- **A, references.** `gpu_ref_spec.json` reproduces EXP53 exactly at the Bailian lengths (Qwen3 α 0.6: 140,794 and 84,184;
  Llama α 0.708 at 35 tok/s: 97,635 and 67,950; all three Llama fits × the R1 factor, maximum taken, `refit_trt` wins
  everywhere). The no-draft fallback does what the docstring says and equals the v5.7 reference for Qwen3 (30,653); for
  Llama it is higher than v5.7's (m4). Search-length references: Qwen3 71,097, Llama 57,019 tok/s.
- **B, reproduction.** 0.9288 (0.7455, 1.0271, 1.0433, 0.9314; $134,776) and 0.807 (0.7097, 0.9829, 0.9221, 0.6595) reproduce
  to four decimals; so do all seven seed scores in Amendment 1.
- **C, table.** Correct against `stage0.json` and the jsonl files: HBM3E 0.909 → 0.915 → 0.929; HBM4 0.984 → 0.749 and 0.807;
  GDDR7 via chiplets 0.724 → 0.742 (same design); GDDR7 on the chip 0.441 / 0.465 / 0.477; dense custom die 0.409 → 0.448;
  36 GB stacks 0.906 (HBM3E) and 0.79 (HBM4); chiplet 4 GB 0.68, 6 GB 0.67; 8 chips on a switch 0.78; 23.4 and 11.7 GB per
  TB/s; 17,342 / 6,643 / 1,536 / 408 counts. Wrong or mislabelled: M4, m1, m2, m3.
- **D.** Invariance: correct. Gate arithmetic: approximately correct for the torus seed; conclusion and scope: M2.
