# L. The hyperscaler custom-accelerator pattern versus NVIDIA HGX B300

Public facts collected 2026-12-13 for about ten explainer slides. All pages were read on that date. Numbers in square
brackets are references (list at the end). Tags:

- **[vendor spec]**: the maker's own page, document or talk.
- **[vendor claim]**: the maker's comparison or marketing claim, not independently checked.
- **[vendor list]**: a published price.
- **[paper]**: a peer-reviewed paper or conference talk.
- **[press]**: a journalist's report.
- **[analyst estimate]**: SemiAnalysis, Epoch AI, HSBC and similar.
- **[derived]**: arithmetic on the tagged inputs, done here.
- **[third party]**: a price aggregator or a hobbyist's notes.

"Not public" means nothing was found after a targeted search. GB = 10^9 B, GiB = 2^30 B, TB/s = 10^12 B/s.
Bandwidths are bidirectional unless marked. FLOPS are dense unless marked.

## 1. Summary table

| Fact | NVIDIA HGX B300 | AWS Trainium2 (Trn2) | Google Ironwood (TPU7x) | Microsoft Maia 200 |
|---|---|---|---|---|
| **Process node** | TSMC 4NP [vendor spec, 3] | 5 nm, per The Register [press, 14]; AWS does not state it | Not public. Press guesses at 3 nm are unsourced. | TSMC 3 nm [vendor spec, 34]; "N3" [vendor spec, 35] |
| **Compute dies** | 2 reticle-sized dies, 208 B transistors, joined by a 10 TB/s NV-HBI link [vendor spec, 3] | 2 compute chiplets plus 2 passive dies [analyst estimate, 15]; "a pair of 5nm compute dies" [press, 14] | 2 compute chiplets, the first dual-die TPU [vendor spec, 25, 26 slide 14] | One SoC die, about 820 mm², over 140 B transistors [vendor spec at Hot Chips 2026, reported by 36; transistors 34]. An 836 mm² estimate also circulates [third party, 37]. |
| **HBM generation, stacks** | HBM3E, 8 stacks of 12-high [vendor spec, 3]. The same post's update note also says 12 stacks; see section 5. | HBM3E, 4 stacks of 24 GB (8-high, 24 Gb dies) [analyst estimate, 15; press, 14]. Firmware runs them at HBM3 speed [analyst estimate, 15]. | HBM3E, 8 stacks of 8-high [vendor spec, 26 slides 14 and 20] | HBM3E, 6 stacks [vendor spec at Hot Chips 2026, reported by 36]; 12-high 36 GB stacks are an inference [third party, 37] |
| **HBM capacity per chip** | 288 GB [vendor spec, 3]. HGX total is 2.1 TB [vendor spec, 1]; Supermicro lists 270 GB per GPU and 2.3 TB per system [vendor spec, 4]. | 96 GiB [vendor spec, 9] | 192 GB [vendor spec, 24]; 192 GiB [vendor spec, 25, 26] | 216 GB [vendor spec, 34, 35] |
| **HBM bandwidth per chip** | 8 TB/s [vendor spec, 3] | 2.9 TB/s [vendor spec, 9] | 7.37 TB/s [vendor spec, 24]; 7,380 GB/s [vendor spec, 25]; 7.3 TB/s [vendor spec, 26] | 7 TB/s [vendor spec, 34] |
| **Peak dense FP8** | 5 PFLOPS per chip [vendor spec, 3]. HGX B300: 72 PFLOPS sparse per 8 GPUs, i.e. 4.5 PFLOPS dense per GPU [vendor spec, 1; derived]. | 1,299 TFLOPS [vendor spec, 9] | 4,614 TFLOPS [vendor spec, 24, 25] | Over 5 PFLOPS [vendor spec, 34] |
| **Peak dense FP4** | 15 PFLOPS per chip [vendor spec, 3]. HGX B300: 108 PFLOPS per 8 GPUs, 13.5 per GPU [vendor spec, 1; derived]. | No FP4 ("not applicable") [vendor spec, 16] | No FP4 figure published. FP8 is the headline. | 10.1 PFLOPS [vendor spec, 35]; FP4 is 2× FP8 and 8× BF16 [vendor spec, 35] |
| **BF16 dense** | 18 PFLOPS per 8 GPUs (36 sparse) [vendor spec, 1] | 667 TFLOPS [vendor spec, 9] | 2,307 TFLOPS [vendor spec, 25] | About 1.26 PFLOPS (10.1 ÷ 8) [derived from 35] |
| **On-chip SRAM** | No total published; 256 KB tensor memory per SM, 160 SMs [vendor spec, 3] | 224 MiB SBUF [vendor spec, 9] | Not public | 272 MB [vendor spec, 34, 35] |
| **Chip power** | Up to 1,400 W per chip [vendor spec, 3]. The HGX B300 GPUs in Supermicro's 8U are 1,100 W [vendor spec, Supermicro datasheet via search excerpt, 5]. | About 500 W [analyst estimate, 15]; AWS publishes none | Not public. Pod: "nearly 10 MW" for 9,216 chips [vendor spec, 24], about 1.1 kW per chip all-in [derived]. | 750 W SoC TDP [vendor spec, 34] |
| **Scale-up link name** | NVLink 5 through 2 NVLink 5 switch chips [vendor spec, 1, 2] | NeuronLink-v3 [vendor spec, 9] | ICI (Inter-Chip Interconnect) [vendor spec, 25] | Ethernet with Microsoft's AI Transport Layer (ATL) and an on-die NIC [vendor spec, 35] |
| **Scale-up bandwidth per chip** | 1.8 TB/s (18 links × 100 GB/s) [vendor spec, 1, 3] | 1.28 TB/s [vendor spec, 9]: 1,024 GiB/s inside the server plus 256 GiB/s between servers [vendor spec, 10] | 1.2 TB/s: 6 links × 200 GB/s [vendor spec, 25]; "9.6 Tb/s" [vendor spec, 28] | 2.8 TB/s (1.4 TB/s each way) [vendor spec, 34, 35] |
| **Topology** | Switched: every GPU reaches the 7 others through NVSwitch [vendor spec, 1] | Direct links, no switch. 16 chips form a "4x4, 2D Torus" [vendor spec, 10]. The UltraServer joins same-coordinate chips of 4 servers in a ring [vendor spec, 10], making a 4×4×4 3-D torus [vendor spec 11; analyst estimate 15]. | Direct links, no packet switch. A 3-D torus for slices of 64 chips or more. Copper links join grid neighbours within the 64-chip rack; the cube's wrap-around links leave its faces as optical links and close through the optical circuit switches (OCS), which also join cubes [vendor spec, 25, 27; paper, 40]. Slices smaller than a whole cube are meshes without wrap-around [vendor spec, 41]. | Hybrid. 4 chips per tray form a "Fully Connected Quad" over "direct, non-switched links" [vendor spec, 34, 35]. Beyond the tray, two tiers of Ethernet switches (tier-0 in the rack, tier-1 between racks) [vendor spec, reported by 36]. |
| **Chips per server, tray, rack** | 8 GPUs per HGX baseboard and server [vendor spec, 1] | 2 chips per compute tray. A server is 8 compute trays plus a CPU tray (16 chips, 18 RU), with 2 servers per rack [analyst estimate, 15]. | 4 chips per tray; 16 trays (64 chips) per rack [vendor spec, 26 slides 22–23; 27] | 4 chips per tray [vendor spec, 34]. About 48 per rack: 6,144 ÷ 128 racks [derived from 34, 36]. |
| **Scale-up domain** | 8 GPUs (NVL8). NVIDIA called it "HGX B300 NVL16" at launch, counting dies [vendor spec, 7]. | 16 chips per Trn2 server; 64 chips per Trn2 UltraServer (4 servers, 2 racks) [vendor spec, 10, 12; analyst estimate, 15] | 64-chip cube per rack; 9,216 chips per pod (144 cubes) with 1.77 PB of shared HBM [vendor spec, 25, 28] | Up to 6,144 chips in one scale-up network [vendor spec, 34]. A Hot Chips slide shows "128 racks with 6000 chips". Maia 200 has no separate scale-out network [vendor spec, reported by 36]. |
| **Host CPUs** | DGX B300: Intel Xeon 6776P [vendor spec, 2]. Supermicro: 2 × Xeon 6700P [vendor spec, 4]. | 2 × Intel Sapphire Rapids per 16-chip server [analyst estimate, 15]; 192 vCPUs per instance [vendor spec, 10] | One host per 4 chips: 224 vCPUs, 960 GB RAM [vendor spec, 25]. 16 (or 8) CPU host trays per rack [analyst estimate, 29]. | Not public |
| **Cooling** | DGX B300 and Supermicro 8U are air-cooled [vendor spec, 2, 4]. Liquid-cooled 4U versions exist [vendor spec, 5]. | Air [analyst estimate, 15]. AWS does not say. | Liquid cold plates, third-generation liquid-cooling plant [vendor spec, 24, 26] | Closed-loop liquid "Heat Exchanger Unit" sidecar [vendor spec, 34]. Supports air- and liquid-cooled data centres [vendor spec, 35]. |
| **Server or rack power** | About 14 kW per DGX B300 [vendor spec, 2]. Supermicro 8U: 6 × 6.6 kW supplies (3+3) [vendor spec, 4]. | About 27 kW per Trn2 rack (32 chips); about 24 kW per Trn2-Ultra rack [analyst estimate, 15] | Not public per rack. About 10 MW per 9,216-chip pod [vendor spec, 24]. | Not public |
| **Height** | 10U (DGX B300) [vendor spec, 2]; 8U (Supermicro, air) [vendor spec, 4] | 18 RU per 16-chip server [analyst estimate, 15] | One rack per 64 chips [vendor spec, 26] | Not public |
| **Scale-out NIC** | 8 × ConnectX-8, 800 Gb/s each [vendor spec, 2, 4] | EFAv3, 3.2 Tb/s per instance [vendor spec, 10] | Jupiter data-centre network [vendor spec, 28] | None; all traffic runs over the scale-up Ethernet [vendor spec, reported by 36] |
| **Software** | CUDA, NCCL, TensorRT-LLM, vLLM [general knowledge, not cited] | Neuron SDK: PyTorch and JAX, NxD Inference, and a vLLM Neuron plugin [vendor spec, 13, 23] | XLA with JAX, MaxText and Pathways; vLLM TPU, now split into vllm-jax and vllm-torchtpu [vendor spec, 28, 32] | Maia SDK (preview): PyTorch, a Triton compiler, the NPL language, a simulator and cost calculator [vendor spec, 34, 35] |

### Context rows

- **GB300 NVL72.** One liquid-cooled rack holds 72 Blackwell Ultra GPUs and 36 Grace CPUs. It has 20 TB of HBM at up
  to 576 TB/s, 130 TB/s of NVLink, and 1,080 PFLOPS of dense FP4 [vendor spec, 6]. Rack power is up to 142 kW
  [vendor spec, NVIDIA reference architecture, in `data/specs.yaml`]. Its scale-up domain is 72 GPUs, all on NVLink
  switch trays.
- **Trainium3.** GA announced 2 Dec 2025 [vendor spec, 20]. It is a 3 nm chip [vendor spec, 12, 20] with 144 GiB of
  HBM3E at 4.9 TB/s, 2,517 TFLOPS MXFP8/MXFP4, and 2.56 TB/s of NeuronLink-v4 per chip [vendor spec, 16]. The
  UltraServer holds up to 144 chips (362 PFLOPS FP8) [vendor spec, 18]. **Trainium3 does move to a switched fabric
  (verified).** AWS says Trn3 uses NeuronSwitch-v1 to connect chips all-to-all, replacing the 2-D torus of earlier
  generations [vendor spec, 17]. The product page calls NeuronSwitch-v1 "an all-to-all fabric" at 2 TB/s per chip
  [vendor spec, 18].
  - Gen1 UltraServer: 64 chips. Pairs are directly linked, with a radix-32 NeuronSwitch between servers and direct
    links between racks [vendor spec, 17].
  - Gen2 UltraServer: 144 chips. 4 chips per server share one NeuronSwitch, with 2 switches per rack and direct links
    between the 2 racks [vendor spec, 17].
- **Maia 100** (Hot Chips 2024). TSMC 5 nm with CoWoS-S, 64 GB HBM2E, and 500 MB of L1/L2. It is rated 700 W, runs
  at 500 W in production, and has 12 × 400GbE back-end ports [press, 38]. Its HBM2E bandwidth of about 1.8 TB/s
  comes from a search excerpt of TechPowerUp, not fetched [press, 38].

## 2. Price and cost signals

| Signal | HGX B300 / NVIDIA | Trainium2 | Ironwood | Maia 200 |
|---|---|---|---|---|
| **Public rental price** | AWS p6-b300.48xlarge Capacity Block: $129.168/h for 8 GPUs, $16.146 per GPU-hour (N. Virginia and Oregon) [vendor list, 21]. InferenceX: $2.26–4.25 per GPU-hour [third party, 39, from `data/specs.yaml`]. | Capacity Block trn2.48xlarge: $35.7608/h for 16 chips, $2.235 per chip-hour (Ohio) [vendor list, 21]. On-demand $103.157/h, about $6.45 per chip-hour, region not given [third party, 22]. | $12.00 per chip-hour on demand, $8.40 on a 1-year commitment, $5.40 on 3 years (us-central1) [vendor list, reported by 31; Google's page 30 is script-rendered and could not be read] | Not rentable as a bare instance; no price is public |
| **Estimated unit cost or price** | GB300: $38–49k per GPU [analyst estimate, Epoch, 33]. Apple reportedly paid $51–55k per GPU [press via 33]. GB300 NVL72 rack: about $3M [analyst estimate, HSBC via 33]. The project uses $425k per HGX B300 server (`docs/final_report.md`). | About $4k unit cost to Amazon [analyst estimate, SemiAnalysis via 33] | Price to Google: median $12k, range $9.8–14.7k; manufacturing cost $4.6–5.5k [analyst estimate, Epoch, 33]. Other estimates: $8k (research firm), $13k (analyst), $12k (The Information) [via 33]. 400k TPUv7 are "~$10 billion in finished racks", about $25k per TPU in a rack [analyst estimate 29; derived]. | Not public (Epoch has no estimate [33]) |
| **Seller's margin** | NVIDIA company gross margin 74.8% GAAP in Q3 FY2027 (to 25 Oct 2026). The Q4 outlook is 71–72%. No data-centre segment margin is reported [vendor spec (filing release), 8]. SemiAnalysis calls it a "4x markup (~75% gross margin)" [analyst estimate, 29]. | Design partners Alchip and Marvell take "much less profit pool" than on TPU [analyst estimate, quoted in 33] | Broadcom, the co-designer, "earns a high margin on the silicon"; no figure given [analyst estimate, 29] | Not public |
| **Why build their own (stated)** | n/a | "30-40% better price performance" than GPU-based P5e/P5en (H200) instances [vendor claim, 12, 13] | 2× perf/W versus Trillium [vendor claim, 24]; about 6× versus TPU v4 [vendor claim, 27]. TCO about 44% below a GB200 server for Google internally, about 41% below GB300 per hour at external prices, and about 52% lower per effective PFLOP for Anthropic [analyst estimate, 29]. | "30% better performance per dollar than the latest generation hardware in our fleet today" [vendor claim, 34]. 3× the FP4 of Trainium3, and FP8 above TPU v7 [vendor claim, 34]. |

**Rental price per unit of HBM bandwidth** [derived, not like-for-like]. These are list rental prices on different
contract terms, with the provider's own margin inside.

| System and price | Rental per TB/s of HBM per hour |
|---|---|
| B300, Capacity Block ($16.146 ÷ 8 TB/s) | $2.02 |
| Trainium2, Capacity Block ($2.235 ÷ 2.9) | $0.77 |
| Ironwood, on demand ($12.00 ÷ 7.37) | $1.63 |
| Ironwood, 3-year commitment ($5.40 ÷ 7.37) | $0.73 |

**Chips needed to equal one HGX B300's memory (64 TB/s, 2.3 TB)** [derived]:

| Chip | For bandwidth | For capacity |
|---|---|---|
| Ironwood | 8.7 | 12 |
| Maia 200 | 9.1 | 10.7 |
| Trainium2 | 22 | 22.4 (at 103 GB per chip) |

The project's "about nine large chips" is the Ironwood or Maia 200 count on the bandwidth basis.

## 3. The shared pattern

The three hyperscaler designs are built the same way.

- **Few large chips.** Each package holds one or two large compute dies, near the reticle limit, plus four to eight
  HBM stacks on a CoWoS-class interposer:
  - Trainium2: 2 dies, 4 stacks [14, 15]
  - Ironwood: 2 dies, 8 stacks [26]
  - Maia 200: one die of about 820 mm², 6 stacks [36]
- **Direct links instead of a central switch, at the 4–64 chip level.** The chips connect to each other directly:
  - Trainium2: a 4×4 torus inside the server, extended to 4×4×4 across the 64-chip UltraServer [10, 15]
  - Ironwood: a 4×4×4 torus in each 64-chip rack. Neighbour links inside the rack are copper; the wrap-around links
    run through optical circuit switches (circuit, not packet, switching), which also join racks into a 9,216-chip
    torus [25, 27, 40]. Corrected 13 Dec (deck review round 34): earlier text called the whole cube torus copper.
  - Maia 200: switchless links among the 4 chips of a tray [34]
- **Chip link bandwidth is low compared with memory bandwidth.** Link bandwidth per chip is 1.2–2.8 TB/s.
  - Ratio of link to HBM bandwidth: 0.44 for Trainium2, 0.16 for Ironwood, 0.40 for Maia 200 [derived].
  - The B300's ratio is 0.23 [derived].
- **The buyer pays cost plus a design partner's margin, not NVIDIA's.** NVIDIA's gross margin is about 75% [8, 29].
  - Analyst unit-cost estimates: about $4k for Trainium2 and $8–14.7k for TPUv7 [33].
  - Estimated price of a Blackwell Ultra GPU: $38–55k [33].
- **Price-performance claims.** Each owner claims a 30–44% gain:
  - AWS and Microsoft make the claim themselves [12, 34].
  - For Google, SemiAnalysis supplies the figure [29].

**Caveats for the slides.** The trend at larger scale is toward switches. Trainium3 replaced the torus with
NeuronSwitch [17]. Maia 200 uses two tiers of Ethernet switches beyond the tray [36]. Ironwood relies on optical
circuit switches to reconfigure the pod and route around failures [27, 28]. "No switch" describes the 4–64 chip
building block, not the whole domain.

## 4. Corrections and confirmations for claims already in the repo

- **Trainium2: 96 GiB, 2.9 TB/s, 16 chips on a 4×4 2-D torus.** All confirmed [9, 10].
  - The collectives page [11] says "2D Torus" and 4 neighbours, but not "4x4". The "4x4, 2D Torus" wording is on
    the Trn2 architecture page [10]. Cite [10] for the grid size.
  - The UltraServer is 64 chips [10, 12].
- **Ironwood: 192 GB, 7.37 TB/s, 3-D torus.** Confirmed [24, 25].
  - Google's docs and the Hot Chips slides say 192 GiB [25, 26]. The blog says 192 GB [24].
  - `docs/final_report.md` rounds the bandwidth to 7.4 TB/s, which is fine.
- **Maia 200: 216 GB HBM3E, "direct links".** Partly correct; reword. The links are direct only within the 4-chip
  tray (the Fully Connected Quad). Beyond the tray the 6,144-chip domain is switched Ethernet [34, 35, 36]. The
  "direct links" line at `docs/final_report.md:677` and `docs/S4_explain_winners.md:60` should say that.
- **"AWS moved Trainium 3 to switched fabrics"** (`A_decode_accelerators.md`, sourced there to press). Now confirmed
  by AWS's own documentation [17, 18]. Gen1 still mixes in direct links.
- **`data/specs.yaml` B300 entries.**
  - `hbm_bw_per_gpu_tbs` = 8.0 can be re-tagged vendor_spec [3].
  - `tdp_per_gpu_w` = 1100 matches Supermicro's HGX B300 rating [5]. NVIDIA's chip maximum is 1,400 W [3].
  - `fp8_dense_pflops_total` = 36 (4.5 per GPU) matches the HGX table [1]. The chip-level figure is 5 PFLOPS [3].
  - `system_power_kw` = 14 and `system_rack_units` = 10 match DGX B300 [2].
  - HGX B300 FP4 dense of 108 PFLOPS per 8 GPUs is confirmed [1].

## 5. Conflicts and uncertainties

1. **B300 HBM capacity.** Three readings disagree:
   - 288 GB per GPU [3]
   - "2.1 TB" per HGX [1, 2]
   - 270 GB per GPU and "2.3TB" per system, on the same Supermicro page [4]

   Eight × 288 GB = 2.304 TB, which is 2.10 TiB. So NVIDIA's "2.1 TB" is probably TiB, and 270 GB is a usable or SKU
   figure. InferenceX reports 268 GB usable [39].
2. **B300 stack count.** NVIDIA's blog says eight 12-high stacks in the memory section, but its update note says 12
   stacks [3]. 288 GB = 8 × 36 GB (12-high, 24 Gb dies) fits eight stacks.
3. **B300 per-GPU peaks.**
   - Chip level, at up to 1,400 W: 5 PFLOPS FP8 and 15 PFLOPS FP4 [3].
   - HGX B300 table: 4.5 PFLOPS FP8 and 13.5 PFLOPS FP4 per GPU [1, derived].

   The gap is consistent with HGX's 1,100 W rating [5]. The project uses the HGX figures.
4. **B300 naming.** At GTC 2025 NVIDIA said "HGX B300 NVL16", counting dies [7]. Current pages say HGX B300 with
   8 GPUs [1].
5. **Trainium2 link bandwidth.** Three figures appear, and they reconcile:
   - 1.28 TB/s per chip [9]
   - 1,024 GiB/s inside the instance plus 256 GiB/s between instances [10]
   - 640 GB/s one way across up to six neighbours [15]

   SemiAnalysis also gives 128 GB/s per X and Y link and 64 GB/s per Z link [15].
6. **Trainium2 process and HBM generation.** The 5 nm figure is from The Register only [14]; AWS states no node.
   SemiAnalysis says HBM3E running at HBM3 speed [15]. Some press says HBM3.
7. **Trainium2 power, server layout, rack power and air cooling** are SemiAnalysis estimates [15]. AWS publishes
   none of these.
8. **Ironwood process node and chip TDP** are not public. The "about 1.1 kW per chip" figure is pod power divided by
   chip count, and it includes hosts, networking and cooling [derived from 24].
9. **Ironwood bandwidth:** 7.37 TB/s [24], 7,380 GB/s [25] and 7.3 TB/s [26]. Capacity: 192 GB [24] versus
   192 GiB [25, 26].
10. **Ironwood price.** The $12.00 per chip-hour and the commitment prices come from a secondary report of Google's
    pricing page [31]. Our fetch of Google's page [30] returned no table. The $1.60 per hour for Anthropic is a
    SemiAnalysis estimate [29].
11. **Maia 200 details.**
    - Die area: 820 mm² as reported from Hot Chips [36], versus an 836 mm² third-party estimate [37].
    - Domain size: "6,144" in Microsoft's blog [34], versus "about 6,000" on a Hot Chips slide [36].
    - Lanes: STH reports "8 Ethernet lanes" in 4 planes [36]. At 1.4 TB/s each way, 8 lanes would need 1.4 Tb/s
      per lane. So "lanes" probably means ports or bundles. Treat the port count as not public.
    - Stack height: inferred [37].
    - Chips per rack: derived [34, 36].
12. **Unit costs** are all analyst estimates with wide ranges [33]. They are not invoices. The HSBC, SemiAnalysis
    and Epoch numbers for NVIDIA include the full system (CPUs, switches, NICs) where noted.
13. **Price-performance claims** are the vendors' own (AWS against H200 instances; Microsoft against unnamed "latest
    generation hardware in our fleet"). None is an independent decode benchmark.
14. **NVIDIA's margin.** 74.8% is a company-wide gross margin [8]. NVIDIA does not report a data-centre segment
    gross margin.

## 6. References: documents

1. NVIDIA, HGX platform page (HGX B300 table). https://www.nvidia.com/en-us/data-center/hgx/
2. NVIDIA, DGX B300 page. https://www.nvidia.com/en-us/data-center/dgx-b300/
3. NVIDIA Technical Blog, "Inside NVIDIA Blackwell Ultra: The Chip Powering the AI Factory Era", Aug 2025. https://developer.nvidia.com/blog/inside-nvidia-blackwell-ultra-the-chip-powering-the-ai-factory-era/
4. Supermicro, SYS-822GS-NB3RT (8U air-cooled HGX B300). https://www.supermicro.com/en/products/system/gpu/8u/sys-822gs-nb3rt
5. Supermicro, HGX B300 datasheet (1,100 W per GPU; 4U liquid-cooled variants). Read via search excerpt only: https://www.supermicro.com/datasheet/Datasheet_Supermicro_NVIDIA_AI_Factories_HGX_B300.pdf ; https://www.supermicro.com/en/products/system/gpu/4u/sys-422gs-nb3rt-alc
6. NVIDIA, GB300 NVL72 page. https://www.nvidia.com/en-us/data-center/gb300-nvl72/
7. NVIDIA Newsroom, "NVIDIA Blackwell Ultra AI Factory Platform Paves Way for Age of AI Reasoning", Mar 2025. https://nvidianews.nvidia.com/news/nvidia-blackwell-ultra-ai-factory-platform-paves-way-for-age-of-ai-reasoning
8. NVIDIA, "NVIDIA Announces Financial Results for Third Quarter Fiscal 2027", 17 Nov 2026. https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027
9. AWS Neuron docs, Trainium2 architecture. https://awsdocs-neuron.readthedocs-hosted.com/en/latest/about-neuron/arch/neuron-hardware/trainium2.html
10. AWS Neuron docs, Trn2 architecture (instances, UltraServer, 4x4 torus). https://awsdocs-neuron.readthedocs-hosted.com/en/latest/about-neuron/arch/neuron-hardware/trn2-arch.html
11. AWS Neuron docs, collective communication (2-D torus, 3-D torus on UltraServer). https://awsdocs-neuron.readthedocs-hosted.com/en/latest/neuron-runtime/about/collectives.html
12. Amazon press release, "AWS Trainium2 Instances Now Generally Available", 3 Dec 2024. https://press.aboutamazon.com/2024/12/aws-trainium2-instances-now-generally-available
13. AWS, EC2 Trn2 product page. https://aws.amazon.com/ec2/instance-types/trn2/
14. The Register, Amazon AI chip (Trainium2), 3 Dec 2024. https://www.theregister.com/2024/12/03/amazon_ai_chip/
15. SemiAnalysis, "Amazon's AI Self Sufficiency: Trainium2 Architecture & Networking" (partly paywalled; BOM and TCO behind paywall). https://newsletter.semianalysis.com/p/amazons-ai-self-sufficiency-trainium2-architecture-networking
16. AWS Neuron docs, Trainium3 architecture. https://awsdocs-neuron.readthedocs-hosted.com/en/latest/about-neuron/arch/neuron-hardware/trainium3.html
17. AWS Neuron docs, Trn3 architecture (NeuronSwitch-v1, Gen1/Gen2 UltraServers). https://awsdocs-neuron.readthedocs-hosted.com/en/latest/about-neuron/arch/neuron-hardware/trn3-arch.html
18. AWS, EC2 Trn3 product page. https://aws.amazon.com/ec2/instance-types/trn3/
19. Tom's Hardware, "Amazon launches Trainium3 AI accelerator…", 5 Dec 2025. https://www.tomshardware.com/tech-industry/artificial-intelligence/amazon-launches-trainium3-ai-accelerator-competing-directly-against-blackwell-ultra-in-fp8-performance-new-trn3-gen2-ultraserver-takes-vertical-scaling-notes-from-nvidias-playbook
20. AWS What's New, "Announcing Amazon EC2 Trn3 UltraServers", Dec 2025. https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-ec2-trn3-ultraservers
21. AWS, EC2 Capacity Blocks pricing. https://aws.amazon.com/ec2/capacityblocks/pricing/
22. Vantage, trn2.48xlarge price listing. https://instances.vantage.sh/aws/ec2/trn2.48xlarge
23. AWS Neuron docs, vLLM Neuron. https://awsdocs-neuron.readthedocs-hosted.com/en/latest/vllm-neuron/docs/index.html
24. Google blog, "Ironwood: The first Google TPU for the age of inference", Apr 2025. https://blog.google/products/google-cloud/ironwood-tpu-age-of-inference/
25. Google Cloud docs, TPU7x (Ironwood). https://docs.cloud.google.com/tpu/docs/tpu7x
26. Google, Hot Chips 2025 Ironwood slides (slide 14 chip, 20 architecture, 22 tray, 23 rack). https://hc2025.hotchips.org/assets/program/conference/day2/61_Google_Ironwood-Final.pdf
27. ServeTheHome, "Google's Ironwood TPU swings for reasoning model leadership at Hot Chips 2025". https://www.servethehome.com/googles-ironwood-tpu-swings-for-reasoning-model-leadership-at-hot-chips-2025/
28. Google Cloud blog, "Ironwood TPUs and new Axion-based VMs for your AI workloads", Nov 2025. https://cloud.google.com/blog/products/compute/ironwood-tpus-and-new-axion-based-vms-for-your-ai-workloads/
29. SemiAnalysis, "TPUv7: Google Takes a Swing at the King" (partly paywalled). https://newsletter.semianalysis.com/p/tpuv7-google-takes-a-swing-at-the
30. Google Cloud, TPU pricing page (script-rendered; not readable by our fetch). https://cloud.google.com/tpu/pricing
31. shattered.io, "Google puts $12/hr price on Ironwood TPU vs Nvidia", updated 16 Nov 2026 (secondary report of [30]). https://shattered.io/google-ironwood-tpu-pricing-vs-nvidia-2026/
32. vLLM blog, "vLLM TPU: a new unified backend supporting PyTorch and JAX on TPU", and vllm-jax docs. https://vllm.ai/blog/vllm-tpu ; https://docs.vllm.ai/projects/vllm-jax/en/latest/
33. Epoch AI, AI chip sales documentation: methodology (price and cost estimates by chip). https://epoch.ai/data/ai-chip-sales-documentation/methodology
34. Microsoft blog, "Maia 200: The AI accelerator built for inference", 26 Jan 2026. https://blogs.microsoft.com/blog/2026/01/26/maia-200-the-ai-accelerator-built-for-inference/
35. Microsoft Tech Community, "Deep dive into the Maia 200 architecture". https://techcommunity.microsoft.com/blog/azureinfrastructureblog/deep-dive-into-the-maia-200-architecture/4489312
36. ServeTheHome, "Microsoft's Maia 200 accelerator at Hot Chips 2026", Aug 2026. https://www.servethehome.com/microsofts-maia-200-accelerator-at-hot-chips-2026/
37. Glenn Klockwood, Maia 200 notes (third party; inferences marked). https://glennklockwood.com/garden/processors/maia-200
38. Maia 100: ServeTheHome Hot Chips 2024 coverage https://servethehome.com/microsoft-maia-100-ai-accelerator-for-azure ; Microsoft Hot Chips 2024 slides (not read) https://www.hc2024.hotchips.org/assets/program/conference/day2/81_HC2024.Microsoft.Xu.Ramakrishnan.final.v2.pdf ; TechPowerUp (bandwidth, search excerpt) https://techpowerup.com/326105/microsoft-unveils-new-details-on-maia-100-its-first-custom-ai-chip
39. SemiAnalysis InferenceX, B300 page (as used in `data/specs.yaml`). https://inferencex.semianalysis.com/chips/b300
40. Jouppi et al., "TPU v4: An Optically Reconfigurable Supercomputer for Machine Learning with Hardware Support for Embeddings", ISCA 2023. "To provide the wraparound links of a 3D torus, the links on the opposing sides must connect to the same OCS"; each 4×4×4 block has 6 × 16 optical links to 48 OCSes (as quoted by the deck's round-34 accuracy review; Ironwood keeps the cube-plus-OCS scheme per Hot Chips 2025 slide 23 [26]). https://arxiv.org/pdf/2304.01433
41. Google Cloud TPU docs, TPU v4 (slices of whole 4×4×4 cubes get wraparound links; smaller slices are meshes). https://docs.cloud.google.com/tpu/docs/v4

## 7. References: pictures

Official images first; third-party re-hosts of official slides are marked.

**NVIDIA HGX B300**
- P1. Blackwell Ultra header image (NVIDIA Technical Blog [3]). https://developer-blogs.nvidia.com/wp-content/uploads/2025/08/Blackwell-Ultra-1024x576-png.webp. The page also has a dual-die block diagram (Figure 1), inline only.
- P2. Blackwell Ultra press image (NVIDIA Newsroom [7]). https://iprsoftwaremedia.com/219/files/20252/nvidia-blackwell-ultra.jpg
- P3. Supermicro 8U HGX B300 server (OEM) [4]: https://www.supermicro.com/files_SYS/images/System/SYS-822GS-NB3RT_main.jpg ; top view with the HGX board: https://www.supermicro.com/files_SYS/images/System/SYS-822GS-NB3RT_callout_top.JPG
- NVIDIA's HGX, DGX B300 and GB300 pages have no direct image URLs; their images are inline placeholders.

**AWS Trainium2**
- P4. Trainium2 chip photo (Amazon press release [12]). https://assets.aboutamazon.com/dims4/default/32568b0/2147483647/strip/true/crop/3708x2508+0+0/resize/1099x743!/quality/90/?url=https%3A%2F%2Fassets.aboutamazon.com%2F6e%2F67%2Fd6b0c9f34048893325823f4f1741%2Faws-trainium2-chip1.png
- P5. Trn2 server sled photo [12]. https://assets.aboutamazon.com/dims4/default/c509e7b/2147483647/strip/true/crop/1922x1082+0+0/resize/1320x743!/quality/90/?url=https%3A%2F%2Fassets.aboutamazon.com%2Fd9%2F55%2Febaa378c47fbbfb9ed0c41e73079%2Famazon-ec2-trn2-instance-server-sled.png
- P6. Trn2 UltraServer photo [12]. https://assets.aboutamazon.com/dims4/default/8816f3c/2147483647/strip/true/crop/480x480+0+0/resize/480x480!/quality/90/?url=https%3A%2F%2Fassets.aboutamazon.com%2Fd3%2Fca%2F868a8ef6755995502631401fa6ff%2Famazon-ec2-trn2-ultraservers.jpg
- P7. Diagram of the 16 chips in a trn2.48xlarge (4×4 torus) [10]. https://awsdocs-neuron.readthedocs-hosted.com/en/latest/_images/trn2.48xlarge.png
- P8. Trn2 UltraServer ring links across 4 instances [10]. https://awsdocs-neuron.readthedocs-hosted.com/en/latest/_images/u-trn2x64.png
- P9. Trainium2 chip architecture diagram [9]. https://awsdocs-neuron.readthedocs-hosted.com/en/latest/_images/trainium2.png
- P10. Trainium3 switched UltraServers [17], Gen1: https://awsdocs-neuron.readthedocs-hosted.com/en/latest/_images/trn3-ultraserver-gen1.svg ; Gen2: https://awsdocs-neuron.readthedocs-hosted.com/en/latest/_images/trn3-ultraserver-gen2.svg

**Google Ironwood**
- P11. Hot Chips 2025 slides [26]:
  - Slide 14: chip photo with spec bullets
  - Slide 20: architecture diagram with 2 TensorCores, 8 HBM3E stacks of 8-high, and the ICI chiplet with 6 links
  - Slide 22: tray photo with 4 liquid-cooled TPUs and OSFP connectors
  - Slide 23: rack drawing with copper ICI inside the rack and optical ICI between racks

  ServeTheHome re-hosts: tray https://www.servethehome.com/wp-content/uploads/2025/08/61_Google_Ironwood-Final-22-800x450.jpg ; rack https://www.servethehome.com/wp-content/uploads/2025/08/61_Google_Ironwood-Final-23-800x450.jpg ; chip https://www.servethehome.com/wp-content/uploads/2025/08/61_Google_Ironwood-Final-14-800x450.jpg ; OCS pod https://www.servethehome.com/wp-content/uploads/2025/08/61_Google_Ironwood-Final-4-800x450.jpg
- P12. Ironwood board, three TPUs with liquid cooling (Google Cloud blog [28]). https://storage.googleapis.com/gweb-cloudblog-publish/images/1_E4cJ2SM.max-1800x1800.png
- P13. Part of an Ironwood superpod [28]. https://storage.googleapis.com/gweb-cloudblog-publish/images/3_WZEo7he.max-1800x1800.png ; cooling distribution units: https://storage.googleapis.com/gweb-cloudblog-publish/images/2_BWW5xwl.max-2000x2000.jpg
- P14. Ironwood architecture diagram (Cloud docs [25]). https://docs.cloud.google.com/static/tpu/docs/images/ironwood-architecture.png
- P15. Spec comparison of 3-D-torus TPUs (Google blog [24]). https://storage.googleapis.com/gweb-uniblog-publish-prod/images/TPUv7_Inline_TPUComparison_v4.width-1200.format-webp.webp

**Microsoft Maia 200**
- P16. Maia 200 chip close-up [34]. https://blogs.microsoft.com/wp-content/uploads/2026/01/Maia200chip.png ; header photo: https://blogs.microsoft.com/wp-content/uploads/2026/01/Maia200_header.jpg
- P17. Maia 200 server blade, top view [34]. https://blogs.microsoft.com/wp-content/uploads/2026/01/server-blade.png
- P18. Maia 200 rack with the HXU cooling sidecar [34]. https://blogs.microsoft.com/wp-content/uploads/2026/01/Maia-rack.jpg
- P19. Microsoft's spec table comparing Maia 200, Trainium3 and TPU v7 [34]. https://blogs.microsoft.com/wp-content/uploads/2026/01/infographic.png
- P20. Hot Chips 2026 slides, re-hosted by ServeTheHome [36]: Fully Connected Quad https://www.servethehome.com/wp-content/uploads/2026/08/Microsoft-Maia-200-Hot-Chips-2026-System-FCQ-Topology-800x450.png ; unified Ethernet scale-up across 128 racks https://www.servethehome.com/wp-content/uploads/2026/08/Microsoft-Maia-200-Hot-Chips-2026-Unified-Ethernet-Scale-Up-800x450.png ; summary slide https://www.servethehome.com/wp-content/uploads/2026/08/Microsoft-Maia-200-Hot-Chips-2026-Maia-200-All-Together-800x450.png
- P21. Scale-up topology figure (Tech Community [35]). https://techcommunity.microsoft.com/t5/s/gxcuf89792/images/bS00NDg5MzEyLVllTEVIVQ?image-dimensions=999x504&revision=9

Image descriptions come from page captions and alt text. Only the Ironwood Hot Chips slides 14, 20, 22 and 23 were
viewed directly. Check the other images before putting them on a slide.
