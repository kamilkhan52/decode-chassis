# Review: Phase 7 sensitivities with speculative decoding on both sides (2026-12-12)

Fresh adversarial reviewer (Opus 5.5), read-only, on the working copy of `experiments/PHASE7_synthesis.md`.

**Verdict: stands with changes.** Price and margin arithmetic is sound and the tables match the JSON. The Llama bound in the context sweep uses the wrong B300 reference (6–17 % too chassis-favourable). Two claims are not supported ("HBM3E better at every context"; dense models in Recommendation 1).

## What I checked and found sound
- **Price shock is cost-only.** `build_design` (evaluator lines 398–401) scales the design's own memory $/GB before `_in_package` (488–491) multiplies by 1/yield and 1/(1−margin); order is irrelevant; HBM designs shock the HBM entry. Largest per-case deviation 1.3e-4. Reproduced HBM4 ×1.5: 0.828 × 0.818 = 0.68. `gddr7_fanout` has `memory_margin: False` (margin hits logic and package only).
- **8k key is on the same basis as other contexts.** Recomputed `best_at_target` × f_r1 without drafts: Qwen3 2k/8k/32k 70,900 / 30,653 / 9,905; Llama 75,987 / 25,529 / 8,120, all matching `speed_context_gpu_cache.json`. `max(spec, nospec)` always takes spec (gain 1.46–3.3×).
- **Llama central rule matches `exp52_central.py`** (refit_trt tau via `E.SETTING`, Pt patched, no-draft chassis at Pt/α₀, no cap); 8k central no-draft reference 19,398 = EXP52 C_trt.
- **Identical Llama values across α from 32k are legitimate cancellation (item iv).** The B300 references at 32k are 11,953 / 14,085 / 16,215 at fixed tp1 B=31, d=3. They scale exactly as (1−α⁴)/(1−α): 1 : 1.178 : 1.357. The chassis is also KV-limited at d=3 (reran Qwen3 HBM3E 32k: `kv_limited: True`), so α cancels. The write-up should say that from 32k both sides run above 35 tok/s per user (HBM4 Qwen3 at 128k: 58), so capacity per dollar sets the result, not the speed target.
- **Table arithmetic** matches the JSON to rounding (one exception, finding 6).

## Findings

**1. Major: the Llama GPU-favourable bound uses EXP52's superseded reference.** In `phase7_spec_context.py`, line 133, `bn` is taken from `speed_context.json`. That value uses reference A, the R1-fitted model × f_r1. EXP63 instead takes `applied_gpu_favourable`, which is EXP52's `applied_new` with reference max(A, B, B_trt) = B_trt at every cell (`exp52_llama_b300.py` lines 123 and 189). B_trt equals the tool's own `central_nospec` × f_r1. The ratio B_trt/A is 1.062 / 1.175 / 1.147 / 1.140 / 1.137 at 2k / 8k / 32k / 64k / 128k. Corrected bounds at α 0.708:
- HBM4: 0.75 (2k), 0.86 (8k), 1.02–1.20 from 32k
- HBM3E: 0.97, 0.97, 0.97–1.06
- Chiplets: 0.68, 0.77, 0.80–0.91

Written ranges become HBM4 0.75–1.23 / 0.86–1.44 / 1.02–2.09; HBM3E 0.97–1.59 / 0.97–1.91; chiplets 0.68–1.24 / 0.77–1.61. **Fix:** use reference max(A, central_nospec × f_r1) for `bn` (or scale by A/max(A, B_trt)); rerun; update text and docstring.

**2. Major: "HBM3E per chip is the better grouped-query design at every context once drafts run on both sides" is not supported.** It fails in three places:
- **Real traffic.** The standing chat values have HBM4 ahead: 0.83–0.97 against HBM3E 0.77–0.89 (`spec_price.json`).
- **Low α.** At α 0.5 and 2k, HBM4 0.952 beats HBM3E 0.893.
- **Llama from 32k.** HBM4 beats HBM3E at both ends: central 1.93 vs 1.75 and 2.09 vs 1.91; bound 1.13 vs 0.97 (corrected).

Recommendation 1 ("grouped-query MoE **and dense** models, long contexts: HBM3E") therefore contradicts the Llama data. **Fix:** narrow to "Qwen3-class, steady model, from 8k"; for dense long context, HBM4 leads.

**3. Major: the HBM4 price framing.** The HBM4 mid of $32/GB is the source's 2027 level. `inputs` src reads "2 USD/Gb 2H26; 4–5 USD/Gb 2027"; low $16 = 2H26, mid $32 = 4 USD/Gb. "HBM prices are forecast to rise in 2027 … at ×1.5 no Qwen3 case reaches 1.0" therefore counts that rise twice for HBM4. On the same source, the 2H26 HBM4 price is ×0.5 of mid, which lies below every HBM4 Qwen3 break-even (0.61–0.92). At ×0.5 the ratios are chat 1.07–1.24 and coding 1.19–1.39. **Fix:** say the HBM4 mid is the 2027 level and the 2H26 price clears break-even; keep "forecast to rise" for HBM3E only.

**4. Minor: the explanation of the mechanism.** From 32k the chassis is KV-limited with drafts (HBM4 B=326, d=2; HBM3E B=386, d=3; reproduced). HBM3E's lead at 32k reproduces as 0.89 (throughput) × 1.294 (C4: $291k vs $225k) ≈ 1.15. HBM4 has the faster step, so the lead comes from capacity and cost per dollar, not mainly from HBM4's lack of compute for verification. **Fix:** one sentence.

**5. Minor: claim (c) holds only at α 0.6.** At α 0.7, HBM4 at 32k is 0.988; at α 0.5, chiplets at 32k are 0.995. The 1.01–1.03 margins sit inside the 0.90–1.08 traffic adjustment. **Fix:** say "at α 0.6, within the traffic adjustment".

**6. Minor: wording.**
- "Moves the break-evens by 0.01–0.15" is true for the Qwen3 rows only. The Llama rows move by up to 0.19 (HBM4 chat 1.741 → 1.928) or off the grid (HBM3E Llama).
- "α moves these by ≤ 0.08": HBM4 Llama 8k moves by 0.085.
- The closing line "never by the 1.5× seen before speculation" conflicts with Llama central 1.65–1.73 (real traffic) and 1.91–2.09 (from 32k).
- "Memory no dearer than today" (Recommendation 1): HBM3E coding needs memory 15 % cheaper at the lower end (break-even 0.85).
- The B300 reference has no measured Qwen3 or Llama run at 8k either (`measured: False`).

**7. Minor:** the EXP57 multiplier (1.166) at 2k–128k assumes the Qwen same-layout factor, measured on 2.2k / 5.8k windows, is context-independent. **Fix:** add as a caveat.
