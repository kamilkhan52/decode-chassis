# Decode chassis: the story so far — video storyboard (13 Dec 2026)

Audience: Kamil (performance-simulation and CXL-memory researcher). Length target ~15 min, ~2,200 narrated words,
voice Kokoro af_heart. Look: the deck's style (light #FBFBF8, Source Serif headlines, IBM Plex Sans, chassis blue,
GPU orange, HBM designs plum, other vendors teal/grey, loss red). Every scene is animated: things build, move, count and
draw in time with the narration; no static slide sits for more than ~4 s without motion.
Narration uses rounded spoken numbers; the screen shows the exact numbers with their tag. Sources: deck v-current
(slides_deck/project/slides), docs/final_report.md (draft 9), registry. Each scene's narration is in
narration/<id>.txt (one cue per line); its page is scenes/<id>.html.

| id | Section | Visual idea (animation beats keyed to cue lines) | Deck sources |
|---|---|---|---|
| s01 | Title | Dark cover. A B300 server box (orange) and a chassis box (blue) slide in from either side; title types in; amber kicker. | cover |
| s02 | Question | The two boxes side by side in the same 10U frame; constraints drop in as badges (10U, 14 kW, 35 tokens/s per user); metric equation assembles: tokens/s ÷ (price + 4 years of energy). | question, terms |
| s03 | Why memory | Animated decode step: weight blocks (377 GB) and KV blocks (75 GB) stream from memory into a compute unit; FLOP counter. Roofline draws; the decode point (122 FLOP/byte) lands far left of the B300 knee (562); "compute idle" shading. | question, step_time |
| s04 | Hypothesis | Swap: expensive HBM GPU fades; many small chips each with GDDR7 tiles pop in on a grid; arrows "cheap bandwidth + capacity", "compute sized to the knee". | gddr7, bandwidth |
| s05 | Fair test | Four pillars rise: measured B300 baseline (45,281 tok/s counter), four-year dollars, hard limits, real traffic traces. Then a simulator scoreboard where each row gets a pass/fail stamp: AISim, Ramulator, CACTI, LLMCompass, Chiplet Actuary, link checker. | baseline, sim_checks, method |
| s06 | First answer | Chassis drawing: 24 chips × 16 GDDR7 on a switch; price tags $138k vs $425k; throughput bar 0.33×; per-purchase-$ bar grows to 1.01 (parity line flashes); then four-year bar shrinks to 0.77; red 17.1 kW warning. | chassis, headline, cost |
| s07 | What failed | Five cards flip over one by one, each with its number and a red "refuted" stamp: NAND tier, serial (CXL-style) memory, custom DRAM, split decode, switchless fabric. | nand_tier, serial_attach, custom_die, split_decode, fabric |
| s08 | Searches | Loop diagram animates: Claude proposes → evaluator → simulators → archive, spinning; score trace climbs to 1.40 then red rule bars slice it back down; final bars 0.53 / 0.49. | search_loop, search_history |
| s09 | The 5× gap | Two bandwidth bars rise to nearly equal (61 vs 64 TB/s); tokens bars split 5.3×; waterfall builds factor by factor (GPU software 1.55, 32 small chips 1.53, compute per byte 1.50, serving 1.22, fabric 1.12, memory 1.09). | bw_gap |
| s10 | Rack level | NVL72 rack fills with 72 GPUs; four chassis fill another rack; per-dollar bars 0.53 / 0.49; energy per token bars 1.2–1.4 J vs 0.46 J. | nvl72_rack |
| s11 | The turn | Memory per chip axis sweeps right; bars of each family grow; attention-group bubbles that spanned chips collapse into one chip each. | mem_per_chip, s4_winners |
| s12 | Paradigm: shapes | Three arrangements morph: 32 small → 9 big HBM chips → 8 GPUs; per-chip TB/s labels count. | para_shapes |
| s13 | B300 anatomy | B300 board assembles: GPUs drop in, HBM stacks click around each, NVSwitch in the middle, links draw; numbers card. | para_b300 |
| s14 | Hyperscaler chips | Three panels in turn: Trainium2 16-chip torus draws; Ironwood cube/pod zooms out; Maia 200 tray; each with its chip numbers counting. | para_trn2, para_ironwood, para_maia |
| s15 | Shared pattern | Bars of per-chip bandwidth and capacity grow for B300, Trainium2, Ironwood, Maia 200, our HBM3E and HBM4 chips; fabric strip: switch vs torus. | para_pattern |
| s16 | Switch vs torus | NVSwitch star vs 3×3 torus; packets animate: attention stays inside each chip, only expert shuffle hops. | para_fabric |
| s17 | Our design | Package builds: two logic dies, HBM stacks, interposer outline, SerDes edge; nine packages tile into a box; numbers card vs B300. | para_design |
| s18 | Where the money goes | Stacked price bars build segment by segment: B300 $425k vs chassis $148k–180k; four-year costs; tokens-per-box bar 0.3–0.7. | para_cost |
| s19 | Drafts and the B300 uplift | Speculative decoding drawn: a small draft model proposes 3 tokens, the big model verifies; both sides get it. The B300's measured ×1.55 over our model appears as a booster on the GPU bar; its uncertainty band (1.33–1.55) for Qwen. | speculation, spec_shortfall, b300_check |
| s20 | Answer by model | Bars grow one by one: R1 0.66; Qwen3 range 0.83–1.08; long conversations 0.99–1.16; Llama 1.65 with a dashed GPU-favourable tick 0.93–1.01; B300 line at 1. | answer, final_readings |
| s21 | What decides it | Four dials turn: seller's margin (0.5 → 0.75: −10 to −32 %), same space (0.3–0.7× tokens per box), Rubin (−36 to −39 %), chassis software parity (R1 → 1.02). | merchant_price, rubin, final_readings |
| s22 | Open and next | Checklist animates: HBM3E traffic-loss diagnosis, B300 Llama data, dense-model replays, final report. | status, plan |
| s23 | Takeaway | Dark close: three lines type in; the two boxes return, the chassis box now drawn as a small HBM accelerator box. | — |
