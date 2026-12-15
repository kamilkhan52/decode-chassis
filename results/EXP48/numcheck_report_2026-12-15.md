# Number check: final_report.md, E69/E70 paragraph and Rubin text (2026-12-15)

Checked: lines 88-91 (Summary), 160, 744-759 (E69/E70), 798-808 (Section 8 Newer GPUs), 853-854 (risk 10) against
EXP69 (stage 0/1, close-out, addendum 3), results/EXP69/alt_refs.json, EXP70 + results/EXP70/analysis.json, EXP48 (main +
"with drafts on both sides" addendum and post-review table), results/EXP48/rubin_spec.json, rubin.json, review_spec_2026-12-15.md, EXP47 line 49.

All Rubin numbers match (0.97 (0.64-1.31), 0.69, 0.36; 1.52/1.11/0.59 from EXP47 and rubin.json; cut 36-39 %; 2.9x -> 2.1-2.5x;
HBM4 primary 0.91-0.97 coding / 0.73-0.83 chat from mid_by_cap 288-250; R1-uplift 0.78-0.83 / 0.62-0.71; HBM3E coding 0.936-0.995
-> 0.94-1.00; timing range chat 0.67 (HBM3E 288 GB 0.672) to 0.83, coding 0.91-1.00; cut 10-25 %; $584k-969k). All E69 numbers
match alt_refs.json (0.949/0.930, 0.986/0.967, 1.099/1.078, x1.039, x1.115, 1.546, x1.33) and EXP69 (HBM4 1.024 / 0.818,
78 proposals, 330 FLOP/byte die bound); E70 0.76-0.86 / 0.94-1.08 match EXP70 item 3 quote; E73 -4 to -5 % matches addendum 3.

Problems:
1. Line 758: "the same as the older HBM3E per-chip design of Section 5.2 (the 9-chip torus replays on the same simulator table)".
   Source: EXP70 part 1 item 1 says only the torus replays on the EXP45 HBM3E seed's table; EXP70 item 3 table gives torus
   0.76-0.81 chat / 0.94-1.00 coding, mesh 0.78-0.86 / 0.99-1.08. Section 5.2's HBM3E per chip at the R1 (GPU-favourable)
   end is 0.77 chat / 0.95 coding. So "the same" holds for the torus only; the mesh's upper ends are 0.09-0.13 higher.
   Corrected: "the torus scores the same as the older HBM3E per-chip design of Section 5.2 (0.77 chat, 0.95 coding at the
   R1 end; it replays on the same simulator table), the full mesh up to 0.86 / 1.08".

Nit (not counted): line 746 "Plain grids over about 60,000 designs": stage 0 scored about 60,750 (17,342 + 41,875 + 1,536);
the refined grids cited in the same sentence (refined.json) add 14,574, so "about 60,000 (stage 0) plus 14,600 refined" is exact.

Verdict: 1 problem
