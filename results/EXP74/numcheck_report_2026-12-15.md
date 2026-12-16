4 mismatches

## Mismatches
1. **Torus at 50 tok/s:** the source is 0.8646, which rounds to 0.86, not 0.87. Replace "0.90 / 0.87 at 50" with "0.90 / 0.86 at 50".
2. **"7–20 % less" (top speed):** the HBM4 seed reaches 360 against the B300's 380 on R1, which is 5.3 % less. The note has the same error. Replace with "the chassis designs reach 5–20 % less than the B300 (… HBM3E full mesh 350 / 270 / 260, 7–10 % less)".
3. **R1 "0.92–0.94 for the replayed designs":** the whole_high_eff values are HBM4 0.916, HBM3E 0.935 and GDDR7 0.901. Replace with "DeepSeek-R1 (0.90–0.93 for the replayed designs; HBM seeds 0.92–0.93; about 0.94–0.95 estimated …)".
4. **Llama central "HBM3E 1.16":** the source is 1.156 on chat and 1.153 on coding. Replace with "(HBM3E 1.15–1.16)".

## Wording issues
- **"No speed from 20 to 75 reaches parity":** the full mesh at 75 on the interpolated reading is 1.003. Proposed: "no speed from 20 to 75 clearly exceeds parity at the GPU-favourable reference (best 1.00, full mesh at 75, interpolated reading)".
- **"Flat to 50":** the full mesh falls 9 % between 20 and 50 (0.99 → 0.90). The note's basis is the change from 35. Proposed: "Flat from 35 to 50 (−3.5 % / −5.4 %)".
- **"HBM4 designs gain at 75 (0.78 → 0.86–0.99)":** this is the HBM4 torus alone, and its starting value is the one at 35 tok/s. Proposed: "From 35 to 75 the HBM4 torus gains (0.78 → 0.86–0.99; HBM4 seed 0.74 → 0.81–0.93) and GDDR7 via chiplets loses (0.71 → 0.57–0.66)."
- **Prefill share:** the quoted ranges are Qwen3 only. For Llama it is 4.45–6.88 (chat) and 4.54–7.03 (coding) with drafts, against 5.93 and 4.05 without. On Llama central chat it falls, so "a larger share than before" is not universal. Proposed: "… for Qwen3 2.8–3.3 (chat) and 2.7–3.1 (coding) at 1.3 PFLOP/s per GPU, against 1.5–1.7 without drafts (Llama 4.5–7.0, against 4.0–5.9)".
- **The 3.0 PFLOP/s lists leave out cells.** Qwen3 coding at the GPU-favourable reading is within 5 % for every HBM design (0.966–1.021). Llama at the bound for HBM4 is more than 5 % behind (0.86–0.93; the note lists it). GDDR7 is more than 5 % behind on Qwen3 (0.78–0.93) and at the Llama bound (0.91–0.92). Proposed additions: "within 5 %: … and Qwen3 coding at the GPU-favourable reading (HBM designs 0.97–1.02)"; "more than 5 % behind: … Llama at the bound for HBM4 (0.86–0.93), and GDDR7 via chiplets except Llama central".
- **E72:** no issues.

## Checked (source value)
| Text | Source | |
|---|---|---|
| 0.99 / 0.96 @20 | 0.986 / 0.958 | ✓ |
| 0.93 / 0.91 @35 | 0.932 / 0.914 | ✓ |
| 0.90 / 0.87 @50 | 0.899 / 0.865 | ✗ |
| 0.87–1.00 / 0.83–0.96 @75 | 0.869–1.003 / 0.828–0.957 | ✓ |
| central 1.13/1.10, 1.08/1.06, 1.05/1.01 | 1.131/1.099, 1.080/1.059, 1.053/1.013 | ✓ |
| central @75 1.02–1.18 / 0.97–1.12 | 1.020–1.178 / 0.973–1.124 | ✓ |
| HBM4 0.78 → 0.86–0.99 | 0.779 → 0.861–0.994 | ✓ |
| 7–20 % less | 5.3–20 % | ✗ |
| x 2.8–3.3 / 2.7–3.1 | 2.79–3.25 / 2.65–3.09 | ✓ |
| Qwen3 chat primary 1.00/0.98/0.98 | 0.999/0.976/0.984 | ✓ |
| Llama bound HBM3E 0.98–1.00 | 0.981–1.002 | ✓ |
| Llama central 1.16 | 1.156/1.153 | ✗ |
| Qwen3 chat GPU-favourable 0.89–0.93 | 0.887–0.934 | ✓ |
| R1 replayed 0.92–0.94 | 0.901/0.916/0.935 | ✗ |
| E72 A2 1.21 / 1.09 | 1.214 / 1.089 | ✓ |
| tapered 1.115 / 1.041 | ports_T same | ✓ |
| whole-chip 1.101 / 0.973 | ports_C same | ✓ |
| ~22 %; 1.013, 0.983 | f 1.2: 1.013; 1.25: 0.983; break-even 1.222 | ✓ |
| drafts 0.62–0.65 / 1.30–1.38 | 0.624–0.652 / 1.305–1.383 | ✓ |

Also matched: @35 0.91–0.93 / 0.93–0.95; Qwen3 coding 1.09/1.06; runs 42.5, 95.2; factors 1.63 / 1.42 (1.634 / 1.415); top speeds 380/300/280 and 350/270/260; measured 319 (318.6); 1.5–1.7 (1.46–1.71); R1 leaders 0.94–0.95 (0.944 / 0.951); GDDR7 0.71 → 0.57–0.66; A3 1.14 / 1.06 (1.138 / 1.060); 56–72 ports against 32. Not checked: the Rubin and E50 figures, which are not in these sources.
