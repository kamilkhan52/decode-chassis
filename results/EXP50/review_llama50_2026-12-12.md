# Fresh adversarial review: EXP50 amendment B (Llama-3.1-70B at 50 tok/s per user)

Reviewer: fresh Opus 5.5 agent, 2026-12-12 02:12 PT. I only read files and ran short checks.
Claim reviewed: HBM4 per chip is 1.44 (chat) / 1.42 (coding) × the B300 per four-year $ at 50 tok/s, and this holds when the
fixed time is moved ±20 %.

**Verdict: stands with changes.** The arithmetic and the replay cells check out. The size of the lead and the stated reason
for it do not. The jump from 35 to 50 tok/s comes entirely from the B300's overhead terms in the step model, and the repo's
own public B200 Llama data contradicts those terms. Calibrated to that data, HBM4's lead is about 1.15–1.2×. Do not put
"~1.4×" or "robust to fixed time" on the deck.

## Blocker

**B1. The B300's overheads, fitted on DeepSeek-R1, are too large for Llama, and they create the jump.**
- In the step model, the B300 reference falls 39 % on chat (79.1k → 48.1k tok/s) and 28 % on coding (34.0k → 24.4k) from
  35 to 50 tok/s. HBM4 falls 8 % (40.7k → 37.4k) and 4 % (28.2k → 27.0k).
- The cause: at 50 tok/s the B300 must use TP2 or TP4. Its fixed time is then 7.03 ms (80 × 57 µs per layer plus 160 × 15 µs
  per collective), and the comm term adds 2.5–3.8 ms at a fitted link efficiency of 0.18. That is 9.5–10.8 ms of the 20 ms
  budget. HBM4's one-chip replicas have no collectives and pay 4.57 ms.
- The public data disagrees. InferenceX B200 TRT FP8 runs (1k/1k, concurrency 4, in
  `data/external/inferencex_2026-12-04/bench_Llama-3.3-70B-Instruct-FP8.json`) give these median TPOTs:

  | | TP1 | TP2 | TP4 | TP8 |
  |---|---|---|---|---|
  | measured | 14.6 ms | 9.7 ms | 6.6 ms | 5.4 ms |
  | step model | 16.3 ms | 13.0 ms | 10.1 ms | 8.6 ms |

  The model's fixed term alone (7.03 ms) is larger than the whole measured TP8 step. The measured runs also carry prefill,
  so the gap is a lower bound.
- A least-squares fit to these points gives 33 µs per layer (model: 53) and 5 µs per collective (model: 14.3). I applied the
  per-layer value to both sides and the collective value to the B300 only. With the traffic factors held, the applied
  values become about:
  - HBM4 at 50 tok/s: **1.20 chat / 1.14 coding** (steady 1.14 / 1.57, was 1.37 / 1.95);
  - HBM4 at 35 tok/s: 0.93 / 0.97;
  - HBM3E at 50 tok/s: 0.71 / 0.77.
- The public data's throughput trend agrees. B200 keeps 0.72–0.79 of its throughput from TPOT ≤ 28.6 to ≤ 20 ms in the runs
  where the concurrency cap does not bind. The model keeps only 0.58 (chat) and 0.69 (coding).

**Fix:** add a sensitivity case with the B300's Llama overheads calibrated to these InferenceX points and the chassis's
per-layer time scaled the same way. Report the result at 50 tok/s as a range of about 1.15–1.45×.

## Major

**M1. The stated mechanism is wrong.**
- **The traffic part does not move.** Applied ÷ steady is 1.025 at 35 and 1.050 at 50 on chat, and 0.724 at 35 and 0.726 at
  50 on coding. The whole gain is in the steady ratio, from the B300's drop (B1).
- **The quoted throughput is on the wrong basis.** "22.8k → 21.0k" is the 8k/1k table basis, not the two traffic windows.
- **HBM4 is still capacity-bound on coding.** Its trace goodput sits on a TTFT cliff: window p99 TTFT is 329 ms at 341
  concurrent requests and 2,064 ms at 350, while median TPOT is only 17.3 ms. Each one-chip replica holds 492k KV tokens,
  too few for the long coding prompts. The chassis factor is 0.73, against 0.69 at 35.

**Fix:** rewrite the mechanism as "the B300 must use TP2/TP4 at 50 tok/s and pays per-layer and per-collective overhead; the
traffic adjustment hardly changes; coding stays capacity-limited."

**M2. The ±20 % band cannot detect B1.** It scales both sides together. On chat it even rises at ×1.2 (1.55), because only the
GPU pays per-collective time. The narrow coding band (1.42–1.43) is therefore not evidence of robustness. **Fix:** replace
it with, or add, the asymmetric case from B1.

**M3. No speculative decoding for Llama on either side** (`drafts_for` returns 0).
- EAGLE-style speculation is public standard practice for Llama-70B in TRT-LLM and SGLang.
- It helps most at high per-user speed on a compute-rich GPU.
- HBM4 gains less: it is compute-bound on chat at 50 tok/s (11.8 ms of non-expert time at batch 83, against a weight-read
  floor of about 7.9 ms).
- This is unquantified, and it points against the chassis.

**Fix:** state it as a caveat next to the claim, or model a draft option on both sides.

## Minor

- **Arithmetic is correct.** All six applied values and both bands recompute exactly from `llama_u50_v2.json` and the GPU
  cache. The binding B300 is the EXP47-layout table (41,962 tok/s chat, 24,541 coding).
- **No cell is grid-, crash- or window-bound.**
  - The chassis table's batch grid goes to 481 per replica. The selected points are about 77 per replica on chat and about
    38 on coding.
  - The B300 table's grid goes to 2,455; it selects about 203.
  - Window shares are 0.67–0.86.
  - Every chat cell, and the B300's coding cells, is TPOT-bound, with window p99 TTFT of 0.29–0.32 s.
- **B300 layout coverage is adequate.** AISim tried TP1/2/4 only, but `best_at_target` searches TP1–8. It picks TP2/TP4
  as run, and still TP2 under the B1 calibration. The weak point is the overheads, not TP8.
- **The 35 and 50 tok/s methods differ.** At 35 (EXP51) the result is steady × chassis factor ÷ B300 factor; at 50 it is
  the max over the B300 variants. The 50 rule is at least as GPU-favourable: coding would be 1.50 under the 35 rule. Say so
  in the note.
- **The R1 measured ÷ model factor is borrowed.** It changes with speed (1.546 → 1.616) and is applied to a dense model
  without a check against Llama data.
