**Verdict: stands with changes.** The fix is correct and every quoted number reproduces. The explanation of the 128k move is wrong (the group floor did most of it, not the excess term), and the stage-2(a) corner crossings are 2–4 % and depend on the 128k basis.

Fresh Opus 5.5 review, 2026-12-15. Pre-fix commit: 820b050d.

1. **The fix is right and complete for the deck and report (no change needed).** I re-ran `physical()` against `E.score()` on all five leaders (CXL box under `cpuless_cxl`): all 20 cells are equal to 4 decimals.
   - Other `serving_params(` users either guard on `isl <= TERM_MAX_ISL` (exp42/68/74) or run only at ≤ 12.4k (`make_table`, exp62/70/34, `bottleneck.py`).
   - *Minor:* add the guard to `make_table`. In `exp73_packaging.py`, assert that the key exists, since the current check skips silently when it is missing.

2. **Major: the stated mechanism is wrong.** `serving_params` turns on two things: the excess term and a 20-sequence floor per data-parallel attention group. At 128k the KV cache caps the batch at 12–20 sequences per group (layouts re-run):
   - torus: 181 sequences in 9 groups (20.1 each), passes the floor;
   - mesh: 154 in 8 groups (19.2), forced to attention TP 2, batch 83;
   - HBM4: 12.6 per group, forced to tensor-parallel attention (the latent cache is replicated), batch 15;
   - CXL box: 14.6 per group, forced to width-8 TP attention.
   The excess term alone costs −13 % (torus, GDDR7, mesh), −15 % (HBM4) and −43 % (CXL). The 1–4 % expectation fit only the torus, which clears the floor by 0.1 sequence.
   *Change:* "at 128k the KV cache holds about 12–20 sequences per attention group, so the 20-sequence floor (set at 8k) forced the mesh, HBM4 and CXL box onto layouts with ½–⅐ of the batch; the excess term alone costs 13–15 % (43 % CXL)."

3. **Basis: "no term" is more defensible, and it leans slightly toward the chassis.**
   - **For no term:**
     - The B300 and NVL72 references never carry the term, yet at 128k the B300 runs 8 data-parallel attention groups of 31 sequences (`best_at_target`), so charging only the chassis is asymmetric.
     - The excess is in units of mean context from the 9–14k traces, but V3.2 reads a fixed 2,048 latents (only the indexer scales with length).
     - The floor is a cliff calibrated at 8k.
   - **How much it could flatter the chassis:** if the trace excess transferred, attention time would grow +45 % on the chassis (9 × 20) against +34 % on the B300 (8 × 31). Net about −3 to −4 % on the 128k cell, about −1 % on the four-workload mean.
   - **Worst plausible case** (excess on the chassis only, no floor): −13 % on the cell, −3.5 % on the mean (CXL −43 % / −13 %).
   - **No 128k evidence exists:** the hook covers R1 only, EXP66 is Qwen3 at 12.4k (adjustment 0.89–1.08), and EXP12 checks only the B300 steady state.
   *Change:* report "excess term on the chassis only, no floor" as the 128k sensitivity.

4. **Recomputed from the JSON files (all match the note):**
   - **V3.2 128k ÷ B300:** torus 0.839 → 0.962, mesh 0.490 → 0.938, HBM4 0.199 → 0.692, GDDR7 0.725 → 0.831, CXL 0.133 → 0.685.
   - **Stage 1, rack-level geometric means** (rebuilt from `per_rack_vs_b300`): 0.365 → 0.377, 0.329 → 0.388, 0.278 → 0.379, 0.312 → 0.323, 0.071 → 0.107.
   - **Stage 2(a), recomputed from the absolute tokens and four-year costs:**
     - mid: torus 0.821 → 0.850, mesh 0.733 → 0.862;
     - torus corners: mid packaging 0.993 → 1.028, high price only 0.986 → 1.020;
     - mesh corners: 0.886 → 1.042, 0.879 → 1.034.
   - **Stage 2(b), mesh with one shared host:** 0.948 / 0.979 / 0.994 × NVL72 and 1.044 / 1.080 / 1.099 × B300.

5. **Major: the verdict sentences are right by the letter, but less robust than they read.**
   - Rule (a): 0.86 < 0.90, so not "closer". Correct.
   - Rule (b): the corners cross 1.0, so "in between". Correct.
   - **Why the crossings are fragile:**
     - Under the §3 sensitivity, the mid-packaging and high-price corners become 1.006 / 0.998 (mesh) and 0.993 / 0.986 (torus).
     - On EXP70's traffic factors, the torus mid-packaging corner becomes 0.95–1.06.
   *Change:* "in between by the rule; the mid-packaging and high-price corners clear 1.0 by 2–4 %, only on the 128k steady basis (0.99–1.01 with the chassis-only excess); only the stacked corner (1.08–1.10) clears robustly."

6. **Major: "full mesh 0.86 (now the best)" overclaims.** EXP69/70 found that the mesh's modelled lead does not appear in AISim (coding −0.6 % against the torus; chat refuted at −10.9 %). `stage2_nvl72.json` holds a traffic reading for the torus only.
   *Change:* "torus 0.85 and mesh 0.86, a tie at model resolution; the mesh lead is not seen in AISim."

7. **Minor: the shared-host groups (0.95–0.99× NVL72, 1.04–1.10× B300) need framing.**
   - The mesh "groups" are disconnected boxes, so this is one host and one enclosure fronting 32 chips in 4 trays. That is below the EXP71 floor of a real PCIe root per box.
   - 0.994 is under stage 2(b)'s 1.0 bar.
   - With the §3 sensitivity it becomes 0.92–0.96× NVL72 and 1.01–1.06× B300.
   *Change:* label it a chassis-favourable bound, never "near parity". The primary stays 0.86.

8. **Minor: process.** The preregistration and the result share commit 7f80600d (23:36:50), so the preregistration was not committed before the run. The result's "23:45 PT" stamp is later than the commit and later than `date` at review time (23:39).
   *Change:* take the stamp from `git log`, and record that both were committed together.

9. **Minor: stale text elsewhere.**
   - In the EXP73 note: the stage-2(a) table and reading (0.82, 0.99, 0.29–0.37), and the stage-2(b) review table.
   - On the deck: slide 9's "0.28–0.37×".
   *Change:* mark them superseded. The new values are 0.32–0.39×, torus groups 0.86 / 0.81 / 0.86 against the single box's 0.930, and mesh 0.949 at every N.

**What survives:** at central inputs a rack of the best chassis gives about 0.39–0.40× a GB300 NVL72 rack's tokens and about 0.85× its tokens per four-year $ [model]. It does not match the NVL72 rack.
