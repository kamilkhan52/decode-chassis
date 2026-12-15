# N. Packaging and space: accelerators per U, power per U, tray and rack fixed costs

Compiled 2026-12-15 by a Claude Opus 5.5 subagent from public sources only (vendor pages, datasheets, OCP
material, press and public analyst articles). All URLs accessed 2026-12-15 unless stated. Tags: `[vendor spec]`,
`[paper]`, `[press]`, `[analyst estimate]`, `[estimate]` (our reasoning shown), `[derived]` (our arithmetic on
tagged inputs). Status: first full pass complete (2026-12-15); gaps listed at the end.

## 1. Air-cooled and liquid-cooled 8-GPU servers

| # | Item | Value | Tag | Source |
|---|---|---|---|---|
| A1 | DGX B300 height | 10U (17.4 x 19 x 35.74 in) | [vendor spec] | [DGX B300 user guide](https://docs.nvidia.com/dgx/dgxb300-user-guide/introduction-to-dgxb300.html) |
| A2 | DGX B300 power | ~14 kW (product page); 14.5 kW busbar / 15.1 kW PSU version; 15 kW system max | [vendor spec] | same; [product page](https://www.nvidia.com/en-us/data-center/dgx-b300/) |
| A3 | DGX B300 kW per U | 1.40 (14 kW / 10U), 1.51 (15.1 / 10) | [derived] | A1, A2 |
| A4 | DGX B300 PSUs | 12 PSUs, N+N (PSU version); busbar version takes power from rack shelves | [vendor spec] | A1 |
| A5 | Supermicro AS-A126GS-TNMR (8x MI355X, air) | 10U; GPU TDP 1,400 W (up from 1,000 W in the 8U MI350X air box); 6 x 6,600 W PSUs (4+2) = 26.4 kW redundant capacity | [vendor spec] | [datasheet](https://www.supermicro.com/en/products/system/datasheet/as-a126gs-tnmr), [press release 2025-11-19](https://www.supermicro.com/en/pressreleases/supermicro-expands-its-portfolio-performance-and-efficiency-driven-air-cooled-ai) |
| A6 | Supermicro AS-4126GS-NMR-LCC (8x MI325X/MI355X, liquid D2C) | 4U; 4 x 6,600 W (2+2) = 13.2 kW non-redundant | [vendor spec] | [datasheet](https://www.supermicro.com/en/products/system/datasheet/as-4126gs-nmr-lcc) |
| A7 | Supermicro HGX B300 air vs liquid | 8U air (SYS-822GS-NB3RT / AS-8126GS-NB3RT, 8 x 1,100 W B300) vs 4U DLC-2 liquid (SYS-422GS-NB3RT-ALC; 95 % heat to cold plates per datasheet, 98 % per press); up to 64 GPUs per rack for 4U liquid, i.e. twice the air rack (Cisco) | [vendor spec] | [SYS-422GS datasheet](https://www.supermicro.com/en/products/system/datasheet/sys-422gs-nb3rt-alc), [Cisco HGX B300 LC data sheet](https://www.cisco.com/site/us/en/solutions/global-partners/supermicro/nvidia-hgx-b300-liquid-cooled-ds.html) |
| A8 | Same GPU TDP air and liquid for B300 | 1,100 W per GPU in the 8U air box and the 4U liquid box; liquid buys height (8U to 4U), not a higher GPU TDP | [vendor spec] | A7 |
| A9 | AMD MI350X / MI355X TDP | MI350X 1,000 W (air, 8U); MI355X 1,400 W (air 10U Supermicro, or liquid 4U) | [vendor spec] | A5, A6 |
| A10 | Intel Gaudi 3 HL-325L (air OAM) | 900 W per OAM, passive (air); 8 per HLB-325 baseboard; servers are 8U (Gigabyte G893/G894-SG1-AAX1) and 6U (Dell XE9680 chassis) | [vendor spec] | [Gigabyte G894-SG1-AAX1](https://www.gigabyte.com/Enterprise/GPU-Server/G894-SG1-AAX1), [Supermicro SYS-822GA-NGR3](https://www.supermicro.com/en/products/system/datasheet/sys-822ga-ngr3), [Dell blog](https://www.dell.com/en-us/blog/experience-choice-in-ai-with-poweredge-and-gaudi3) |
| A11 | Gigabyte Gaudi 3 air AI POD | up to 62 kW per rack, air (the search summary's "32 x 8U servers per rack" is a misreading; 32 accelerators = 4 x 8U servers per rack is the consistent reading) | [vendor spec], reading [estimate] | [Gigabyte AI-AC-POD](https://www.gigabyte.com/Enterprise/GIGAPOD-Pod-Scale/AI-AC-POD_Intel-Gaudi-3) (page refused automated fetch; value from search snippet) |
| A12 | Tenstorrent Galaxy Blackhole (air) | 6U, 32 Blackhole chips (300 W TDP each, 32 GB GDDR6 each), one EPYC 9004 host inside; 8–10 kW average, 12 kW max (configurable to 14.5 kW); so **2.0 kW per U air** at 12 kW, 5.3 chips per U | [vendor spec] (Tenstorrent page via search; Flopper spec sheet) | [Tenstorrent Galaxy](https://tenstorrent.com/hardware/galaxy), [Flopper spec sheet](https://flopper.io/system/tenstorrent-galaxy-blackhole/spec-sheet) |
| A13 | Tenstorrent Galaxy price | from $110k (HPCwire, GA 2026-05) vs $160k (Tenstorrent page); 4-system supercluster $440k (Register) vs $640k (Tenstorrent page) | [press]/[vendor spec], conflict | [HPCwire 2026-05-01](https://www.hpcwire.com/aiwire/2026/05/01/tenstorrent-announces-general-availability-of-galaxy-blackhole-ai-system/), [The Register 2026-04-28](https://theregister.com/2026/04/28/tenstorrent_galaxy_blackhole_ai_servers_ga) |
| A14 | Groq GroqRack (GR1-C9A, air) | 42U, up to 64 chips (8 GroqNodes x 8 chips; GroqNode 4 kW max, 4U), 35 kW max rack; 4 x 17.3 kW PDUs 2N; GroqChip max 300 W, TDP 215 W, avg 185 W. That is 1.0 kW per node-U, 0.83 kW per rack U | [vendor spec] | [GroqRack brief v1.7](https://groq.com/wp-content/uploads/2024/08/GroqRack™-Compute-Cluster-Product-Brief-v1.7.pdf) |
| A15 | Cerebras CS-3 | 15U (Cerebras) or 16U (ServeTheHome), 23 kW peak sustained, internally liquid-cooled wafer with air or facility-water heat rejection: 1.4–1.5 kW per U | [vendor spec], height conflict | [Cerebras system page](https://cerebras.net/system/), [ServeTheHome](https://www.servethehome.com/?p=103296) |
| A16 | Supermicro SYS-422GS-NB3RT-ALC detail | 4U, HGX B300 8-GPU, 2 x Xeon 6700 (<=350 W), 4 x 6.6 kW (2+2) PSUs, so <= 13.2 kW per system = **<= 3.3 kW per U**; 6 x 80 mm fans for the ~5 % residual air heat; 117 kg gross; sold only as a complete liquid-cooled rack | [vendor spec]; kW/U [derived] | [SYS-422GS-NB3RT-ALC datasheet](https://www.supermicro.com/en/products/system/datasheet/sys-422gs-nb3rt-alc) (PDF dated 2026-12-11) |
| A17 | AMD MI355X liquid racks | "up to 128 GPUs per rack" (16 nodes x 8 x 1.4 kW MI355X): 16 x 1.4 kW x 8 = 179 kW of GPU TDP alone; 16 x 4U = 64U does not fit a 48U rack, so the 128-GPU rack must use thinner (2–3 OU) liquid nodes or count a rack pair. Not reconciled here | [vendor spec] claim; arithmetic [derived]; conflict flagged | [AMD blog 2025](https://amd.com/en/blogs/2025/amd-delivering-open-rack-scale-ai-infrastructure-to-unlock-agentic-ai.html), [The Register 2025-06-12](https://www.theregister.com/special-features/2025/06/12/amd-zeroes-in-on-nvidias-blackwell-with-mi350-series-gpus/1159606) |
| A18 | AMD Helios (MI455X) | 72 GPUs per double-wide ORW (Open Rack Wide) rack; MI455X up to 2,500 W TBP liquid (EAM module); 72 x 2.5 kW = 180 kW for GPUs alone | [vendor spec]; sum [derived] | [AMD Helios MI455X brief](https://www.amd.com/content/dam/amd/en/documents/products/accelerators/instinct/amd-instinct-helios-mi455x.pdf), [AMD Helios blog](https://amd.com/en/blogs/2025/amd-helios-ai-rack-built-on-metas-2025-ocp-design.html) |

## 2. Liquid-cooled racks and trays

| # | Item | Value | Tag | Source |
|---|---|---|---|---|
| L1 | GB300 NVL72 compute tray | 1U (43.6 mm), 438 mm wide, 766 mm deep (799 mm with water connections), 29 kg; 2 Grace + 4 B300; 8 dual-rotor 40x56 fans | [vendor spec] | [Lenovo Press LP2357](https://lenovopress.lenovo.com/lp2357-lenovo-nvidia-gb300-nvl72-rack-scale-ai) |
| L2 | GB300 compute tray component TDP | GPU 1,100 W, Grace 300 W; GPUs + CPUs = 5.0 kW per tray (tray total with CX-8, DIMM-less LPDDR, fans, BlueField: est. 5.5–6.5 kW) | [vendor spec] components; tray total [estimate] | L1 |
| L3 | GB300 NVL72 rack | 48U, 18 compute trays + 9 switch trays (1U, 17 kg each) + 6 or 8 power shelves (33 kW each, 6 x 5.5 kW PSU, >=97.5 % eff.) | [vendor spec] | L1; [NVIDIA RA components](https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory/latest/components.html) |
| L4 | GB300 NVL72 rack power | 135 kW TDP, up to 155 kW peak (Lenovo); up to 142 kW (NVIDIA RA); up to 140 kW (Gigabyte) | [vendor spec] (conflict across vendors, 135–142 kW) | L1, L3, [Gigabyte](https://www.gigabyte.com/Enterprise/GIGAPOD-Pod-Scale/AI-DLC-POD_NVIDIA-GB300-NVL72) |
| L5 | GB300 NVL72 rack dimensions | 600 mm wide, 1,068 mm deep (1,200 with extension), 2,294 mm tall; busbar 1,400 A | [vendor spec] | L1 |
| L6 | GB300 NVL72 heat split | ~90 % liquid, ~10 % air | [vendor spec] | L1 |
| L7 | GB300 NVL72 coolant flow | 59 LPM at 25 C supply ... 119 LPM at 40 C, 177 LPM at 45 C; max inlet 45 C; 1 CDU per rack in BOM | [vendor spec] | L1 |
| L8 | GB300 NVL72 kW per U | 135 / 48 = 2.8 kW per rack U overall; per compute-tray U about 5.5–6.5 kW | [derived] | L2–L4 |
| L9 | ORv3 33 kW power shelf | 1 OU, 6 x 5.5 kW PSUs (27.5 kW at 5+1); Vertiv PowerDirect 3000: 33 kW, 673.5 A at 49 V DC in one 1.87-in OU | [vendor spec] | [Murata on OCP marketplace](https://www.opencompute.org/marketplace/facilities-physical-infrastructure/murata-33kw-21-1ou-open-rack-v3-power-shelf/), [Vertiv](https://www.vertiv.com/en-us/products-catalog/critical-power/dc-power-systems/Vertiv-PowerDirect-3000-33kW-50-VDC-Power-Systems/) |
| L10 | ORv3 vertical busbar ratings | 400 A, 700 A, 1,400 A; liquid-cooled 5,000 A. At 50 V: 20 / 35 / 70 / 250 kW | [vendor spec]; kW [derived] | [Legrand ORv3](https://www.legrand.com/datacenter/en/resources/data-center-insight-library/application-briefs/orv3-open-compute-products) |
| L11 | NVL72 compute tray power (Morgan Stanley, via igor'sLAB) | each compute tray "at least 6.6 kW", of which 6.2 kW needs liquid cooling; 18 compute + 9 switch trays | [analyst estimate] via [press] | [igor'sLAB](https://www.igorslab.de/en/nvidia-nvl72-liquid-cooling-reaches-50-000-dollars-next-generation-surpasses-everything/) (search snippet; page refused fetch) |
| L12 | Google Ironwood (TPU7x) | 4 chips per host tray, 16 trays = 64 chips per rack ("cube"), liquid cooled; >100 kW per rack (secondary, Wccftech); 9,216-chip pod "nearly 10 MW" (about 1.08 kW per chip all-in) | [vendor spec] layout; rack kW [press] | [Google Cloud blog](https://cloud.google.com/blog/products/compute/inside-the-ironwood-tpu-codesigned-ai-stack), [Google blog](https://blog.google/innovation-and-ai/infrastructure-and-cloud/google-cloud/ironwood-tpu-age-of-inference/), [ServeTheHome Hot Chips 2025](https://www.servethehome.com/googles-ironwood-tpu-swings-for-reasoning-model-leadership-at-hot-chips-2025/) |
| L13 | Microsoft Maia 200 | 750 W SoC TDP; 4 chips per tray, direct non-switched links; closed-loop liquid (Heat Exchanger Unit, a sidecar that rejects to room air) and air-cooled variants; rack 48 chips (12 trays), about 64 kW (StorageReview only) | [vendor spec] chip/tray; rack [press] | [Microsoft blog 2026-01-26](https://blogs.microsoft.com/blog/2026/01/26/maia-200-the-ai-accelerator-built-for-inference/), [StorageReview](https://www.storagereview.com/sv/news/microsoft-maia-300-hbm4-n2p-chiplet-96-accelerator-rack) |
| L14 | AWS Trn2 server | 16 Trainium2 per Trn2 instance on 8 compute blades (2 chips each) + 2 x86 hosts; UltraServer = 4 Trn2 servers = 64 chips (2 racks per SemiAnalysis); rack kW not public (Register: "unknown") | [vendor spec]/[press] | [AWS Trn2](https://aws.amazon.com/ec2/instance-types/trn2/), [The Register 2025-07-04](https://www.theregister.com/2025/07/04/project_rainier_deep_dive/) |
| L15 | Busbar conflict | Lenovo lists a 1,400 A busbar for a 135 kW rack, but 135 kW / 50 V = 2,700 A. Either the rack has more than one busbar segment, or 1,400 A is per segment (power shelves sit top and bottom). Do not use 1,400 A x 50 V = 70 kW as a rack cap | [derived] | L5, L10 |

## 1b. Air-cooling limits (rack and device)

| # | Item | Value | Tag | Source |
|---|---|---|---|---|
| AL1 | Uptime Institute tiers | perimeter (room) air up to 20–25 kW per rack; close-coupled air (in-row, rear door) up to ~50 kW; sidecar liquid-to-air CDUs 40–70 kW; liquid typical above 50 kW | [analyst estimate] | [Uptime Institute 2025 report](https://intelligence.uptimeinstitute.com/entity_pdf/node/2585/pdf) (via search excerpt) |
| AL2 | Other secondary thresholds | ~20 kW (conventional room air), ~35 kW ("air no longer viable"), ~50 kW (attributed to Uptime) | [press] | [Data Center Knowledge](https://www.datacenterknowledge.com/ai-data-centers/ai-rack-density-s-real-limits-power-cooling-failure-risk) |
| AL3 | OAM/UBB air budget | 8-OAM UBB should run at <= 0.158 CFM/W (11.2 C rise at 35 C inlet); >460 CFM through the UBB for 400 W OAMs; reference heatsinks saturate beyond ~500 CFM (125 CFM per heatsink): "air-cooled heatsinks will become a limiting factor" at higher OAM power | [vendor spec] (OCP) | [OCP OAI UBB design spec v1.0](https://www.opencompute.org/documents/ocp-oai-universal-baseboard-design-specification-v1p0-pdf/) |
| AL4 | Highest shipping air-cooled accelerator TDPs | MI355X 1,400 W in a 10U air box (A5); B300 1,100 W in 8U/10U (A1, A7); Gaudi 3 900 W passive OAM in 8U (A10). Practical air limit per package today is ~1.0–1.4 kW, and only in 8–10U 8-GPU boxes (1.25–1.0 U per GPU) | [vendor spec], limit [estimate] | A5, A7, A10 |
| AL5 | Air-cooled kW per U, measured systems | DGX B300 1.4–1.5; Supermicro 10U MI355X about 1.3–1.5 (8 x 1.4 kW + ~2–3 kW host = 13–14 kW / 10U, [estimate]); Tenstorrent Galaxy 2.0 (12 kW / 6U, 300 W chips); Groq node 1.0 (4 kW / 4U); Cerebras CS-3 1.4–1.5 | [derived] | A1–A15 |
| AL6 | Air-cooled racks, practical | two DGX B300 per rack is common at ~30 kW (one per rack at 15 kW in legacy halls); four 8-GPU air boxes = 56–62 kW needs close-coupled cooling (Gigabyte Gaudi 3 POD: 62 kW, A11) | [estimate] from A2, A11, AL1 | — |

## 3. Module and board footprint

| # | Item | Value | Tag | Source |
|---|---|---|---|---|
| M1 | OAM module | 102 x 165 mm (168 cm2), PCB 1.57–3.20 mm thick; 1.0 spec: 350 W at 12 V, 700 W at 48 V | [vendor spec] (OCP) | [Meta engineering 2019-03-14](https://engineering.fb.com/2019/03/14/data-center-engineering/accelerator-modules/), [OAM spec v1.5](https://opencompute.org/documents/ocp-accelerator-module-design-specification-v1p5-final-20220223-docx-1-pdf) |
| M2 | OAM keep-out on baseboard | 103 x 166 mm | [vendor spec] | [OAM slides (SlideShare)](https://www.slideshare.net/slideshow/odsa-ocp-accelerator-module-and-the-infrastructure-139424287/139424287) |
| M3 | UBB v1.0 board | **417 mm wide x 585 mm long** (2,439 cm2) for 8 OAMs; fits 19-in and 21-in chassis; 5.6 kW at 54 V for 8 x 700 W; 8 OAMs occupy 8 x 168 = 1,346 cm2 = 55 % of the board | [vendor spec]; share [derived] | [OCP OAI UBB v1.0](https://www.opencompute.org/documents/ocp-oai-universal-baseboard-design-specification-v1p0-pdf/) |
| M4 | UBB 2.0 | based on NVIDIA HGX H100 baseboard physical spec contributed to OCP; base spec r2.0 v1.0 dated 2023-09-14 | [vendor spec] | [OCP blog](https://www.opencompute.org/blog/nvidia-contributes-h100-tensor-core-based-hgx-baseboard-physical-spec-to-ocp-oai-project) |
| M5 | B200/B300 package | 2 reticle-size dies (~800 mm2 each, ~1,600 mm2 silicon) on CoWoS-L with 8 HBM3E stacks; no public mm package outline found. CoWoS-L substrates today up to ~80 x 80 mm, next gen ~100 x 100 mm | [press]; size range [estimate] | [TechInsights B200 packaging](https://www.techinsights.com/blog/nvidia-blackwell-b200-high-performance-interconnect-and-packaging-analysis), [Tom's Hardware CoWoS](https://www.tomshardware.com/tech-industry/nvidia-shifts-to-cowos-l-packaging-for-blackwell-gpu-production-ramp-up) |
| M6 | 19-inch 1U chassis | outer width 437 mm (17.2 in), 43–44 mm tall; GB300 compute tray 438 x 766 mm (799 with water QDs), 1U = 43.6 mm; usable PCB width ~420–430 mm, usable depth ~700–760 mm, so **~3,000–3,300 cm2 board per 1U sled** (one 417 x 585 UBB fits with ~150 mm left for host/PSU/fans) | [vendor spec]; usable [estimate] | [Supermicro 1U chassis](https://supermicro.com/products/chassis/1U/113/SC113MTQ-563CB), L1 |
| M7 | ORv3 (21-inch) tray | OU = 48 mm (1.89 in); ORv3 21-in equipment width ~537 mm, giving ~25 % more board width than a 19-in sled (from the 21-in vs 19-in standards, [estimate]); ORv3 racks also accept 19-in RU gear | [vendor spec] OU height; width [estimate] | [Legrand ORv3](https://www.legrand.com/datacenter/en/resources/data-center-insight-library/application-briefs/orv3-open-compute-products), L9 |
| M8 | Density points from trays | GB300 tray: 4 GPUs + 2 CPUs in 1U liquid (about 5.5–6.6 kW/U); Ironwood: 4 chips per tray (liquid); Maia 200: 4 x 750 W per tray; Tenstorrent Galaxy 32 x 300 W in 6U air (5.3 chips per U); Trn2: 2 chips per blade | [vendor spec] | L1, L12–L14, A12 |

## 4. Costs

| # | Item | Value | Tag | Source |
|---|---|---|---|---|
| C1 | In-rack liquid cooling, GB300 NVL72 | $49,860 per rack (GB200 ~$42k; Vera Rubin ~$55.7k): compute tray ~$2,260 each (x18 = $40,680), switch tray ~$1,020 each (x9 = $9,180); cold plates ~$300 per GPU/CPU, ~$200 per NVSwitch (Rubin: $400 each). Per kW: $49,860 / 135 kW = **$369/kW**; per compute tray $2,260 / 6.2 kW cooled = $365/kW | [analyst estimate] (Morgan Stanley, Nov 2025, via press); per kW [derived] | [TechPowerUp 2025-11-05](https://www.techpowerup.com/342650/liquid-cooling-for-nvidia-gb300-blackwell-ultra-nvl72-costs-nearly-usd-50-000), [Tom's Hardware](https://www.tomshardware.com/pc-components/cooling/cooling-system-for-a-single-nvidia-blackwell-ultra-nvl72-rack-costs-a-staggering-usd50-000-set-to-increase-to-usd56-000-with-next-generation-nvl144-racks), [igor'sLAB](https://www.igorslab.de/en/nvidia-nvl72-liquid-cooling-reaches-50-000-dollars-next-generation-surpasses-everything/) |
| C2 | Conflict on C1 | Tom's Hardware is reported to give $2,660 per compute tray for GB300; the others give $2,660 as the Rubin figure. The $49,860 total is consistent with $2,260 (GB300) | [press] conflict | C1 |
| C3 | In-rack CDU option | ~$32k for a 250 kW CDU on a GB300 NVL72 purchase order: **~$128/kW** of CDU capacity (~$237/kW of a 135 kW rack) | [press] (purchase orders reviewed by Data Gravity) | [Wing VC, Aug 2026](https://www.wing.vc/content/how-much-does-an-nvidia-nvl72-cost) |
| C4 | D2C liquid cooling build cost (CDU + manifolds + cold plates) | $300–500 per kW (immersion $1,000+/kW) | [analyst estimate] (equity research blog, expert calls) | [Deep Fundamental Research](https://deepfundamental.substack.com/p/deep-dive-liquid-cooling) |
| C5 | GB300 NVL72 rack price | just under $5.0M without in-rack CDU (purchase orders, Aug 2026); $6–6.5M media; deployed ~$5.68M; GB200 ~$2.8–3.4M. Compute trays ~87 % of value; "power shelves, busbar, cold plates, steel, cabling, integration" together < 8 % (< ~$400k) | [press]/[analyst estimate] | C3 |
| C6 | Facility cooling plant | air $1.5–2.0M per MW IT; direct-to-chip liquid $3.0–5.2M per MW (i.e. $1,500–2,000/kW vs $3,000–5,200/kW); all-in build $10–13M per MW | [analyst estimate] (construction firm, Nov 2026) | [Terrapin CG](https://terrapincg.com/news/liquid-cooling-vs-air-cooling-data-center-cost-2026) |
| C7 | Facility, all-in | US/Canada $8.9–23.3M per MW (2026 guide, +21 % vs Q4 2024), excluding IT; APAC $7.9–19.2M per MW | [analyst estimate] | [Cushman & Wakefield 2026 guide](https://www.cushmanwakefield.com/en/united-states/insights/data-center-development-cost-guide), [IREI summary](https://irei.com/news/cushman-wakefield-releases-2026-data-center-development-cost-guide-citing-21-rise-in-per-mw-construction-costs/) |
| C8 | Conflict on liquid premium | Schneider (2020): 2 MW hall at 10 kW/rack, air $7.02/W vs liquid $6.98/W (parity); at 40 kW/rack liquid ~14 % cheaper. Terrapin (C6): cooling plant ~2x for liquid. Difference: plant-only vs whole facility, and density | [paper]/[analyst estimate] | [Schneider blog 2020-02-24](https://blog.se.com/datacenter/architecture/2020/02/24/liquid-vs-air-cooling-which-is-the-capex-winner/), C6 |
| C9 | Colocation | ~$196 per kW-month wholesale, North America H2 2025 | [analyst estimate] (Encor Advisors via Wing) | C3 |
| C10 | Server PSUs (retail) | Supermicro 6,600 W PWS-6K61G-2R $3,505 (Newegg) = $531/kW; 2,600 W PWS-2K60A-1R $672 (Supermicro store) and PWS-2K63A-1R $862 (CDW) = $260–330/kW. OEM volume prices are well below retail | [vendor spec] retail list | [Newegg](https://www.newegg.com/p/14U-008D-000J0), [Supermicro store](https://store.supermicro.com/us_en/server-accessories/power-supplies.html?utm=smc), [CDW](https://www.cdw.com/product/supermicro-redundant-1u-power-supply/7875648) |
| C11 | ORv3 33 kW power shelf | no public price found; PSUs and power-management controllers sold separately (Advanced Energy). Estimate **$4k–8k per 33 kW shelf incl. 6 PSUs ($120–240/kW)**: OEM PSU volume ~$0.1–0.2/W, i.e. well under the $260–530/kW retail of C10 | [estimate] | [Advanced Energy ORv3 shelf](https://www.advancedenergy.com/en-us/products/ac-dc-power-supply-units/power-shelves/ocp-compliant/orv3-shelf/) |
| C12 | Rack enclosure | APC NetShelter SX 42U 600 x 1,070 mm: $1,558–2,427 without sides (CDW, Zones), $2,643 with sides (SHI, MSRP $3,615) | [vendor spec] distributor price | [CDW](https://cdw.com/product/apc-by-schneider-electric-netshelter-sx-42u-600mm-wide-x-1070mm-deep-enclos/2856616), [SHI](https://www.shi.com/product/26864119/APC-NetShelter-SX-Enclosure-with-Sides) |
| C13 | Rack PDUs | not found; estimate $1.5–3k per 3-phase metered/switched 17–22 kW PDU, 2–4 per air rack (2N) = $3–12k | [estimate] (typical distributor range, not checked this pass) | — |
| C14 | Tray fixed cost (non-accelerator), estimate | 1U liquid tray without host CPU: sheet metal, rails, fans, BMC, mainboard, cabling $1.5–4k + liquid cooling $1.0–2.7k (C1 scaled to tray power) + power share $0.7–1.5k (shelf $/kW x tray kW); with host CPU add $2–6k (x86 or Grace + DRAM) | [estimate] from C1, C10, C11 | — |

## 5. CPU-less trays, host sharing and many-chip boxes

| # | Item | Value | Tag | Source |
|---|---|---|---|---|
| H1 | GB300 NVL72 host ratio | 36 Grace for 72 GPUs = **1 CPU per 2 GPUs** (2 Grace + 4 GPU per tray); Grace 300 W | [vendor spec] | L1 |
| H2 | HGX/DGX B300 host ratio | 2 x86 CPUs per 8 GPUs (1 per 4) | [vendor spec] | A1 |
| H3 | AWS Trn2 | 2 x86 hosts per 16 Trainium2 (1 per 8) | [press] | L14 |
| H4 | Google Ironwood | 1 host per 4-chip tray | [vendor spec] | L12 |
| H5 | Tenstorrent Galaxy | 1 EPYC 9004 per 32 chips in 6U; chips talk over on-board Ethernet, the host only drives | [vendor spec] | A12 |
| H6 | Groq GroqRack | 8 GroqNodes (8 chips, 4U, 4 kW each) per 42U, 64 chips, 35 kW max | [vendor spec] | A14 |
| H7 | NVIDIA Groq 3 LPX | 256 LPUs per MGX liquid-cooled rack (rack kW not published) | [vendor spec] | [NVIDIA LPX page](https://www.nvidia.com/en-gb/data-center/lpx), [NVIDIA dev blog](https://developer.nvidia.com/blog/how-nvidia-groq-3-lpx-deterministic-execution-drives-power-efficient-high-interactivity-inference-on-nvidia-vera-rubin) |
| H8 | Cerebras CS-3 | 1 wafer, 15–16U, 23 kW; CS-4 reported at 125–135 kW per rack | [vendor spec]/[analyst estimate] | A15, [SemiAnalysis CS-4](https://newsletter.semianalysis.com/p/cerebrass-next-generation-cs-4-fast) |
| H9 | BlueField-3 self-hosted (B3220SH) | 16 Arm cores, 48 GB DDR5, PCIe Gen5 x16 root complex (can host NVMe and GPUs), FHHL card; needs >=75 W slot plus 8-pin aux (so ~75–150 W [estimate]); price not public | [vendor spec] | [ServeTheHome](https://www.servethehome.com/nvidia-bluefield-3-self-hosted-version-arm-dpu/), [NVIDIA BMC platforms](https://docs.nvidia.com/networking/display/bfbmc/supported+platforms+and+interoperability) |
| H10 | Maia 200 | 4 chips per tray, rack 48 chips (~64 kW, single secondary source) | [vendor spec]/[press] | L13 |

## 6. Inputs to use (recommended for the packaging and space model)

| Input | Low | Mid | High | Basis |
|---|---|---|---|---|
| kW per U, air (box level) | 1.0 | 1.5 | 2.0 | Groq node 1.0; DGX B300 1.4–1.5; MI355X 10U ~1.3–1.5; Tenstorrent Galaxy 2.0 with 300 W chips. Above ~1.5 kW/U needs many small (<=300–400 W) packages |
| kW per U, liquid (tray level) | 3.3 | 6.0 | 7.5 | HGX B300 4U liquid <= 13.2 kW/4U = 3.3 (A16); GB300 compute tray 5.5–6.6 kW in 1U; high is an [estimate] for next-generation 1U trays |
| kW per rack U, liquid (whole rack incl. switch trays and shelves) | 2.5 | 2.8 | 3.2 | 120 / 135 / 155 kW over 48U |
| Accelerators per 1U, air | 0.8 at 1.0–1.4 kW | 2 at ~500 W [estimate] | 5.3 at 300 W | 8 per 8–10U; Galaxy 32 per 6U |
| Accelerators per 1U tray, liquid | 4 at 1.1–1.4 kW | 4 at 750 W–1.1 kW | 8–12 at 300–500 W [estimate] | GB300, Ironwood, Maia 200 all put 4 per tray; high case is bounded by ~3,000–3,300 cm2 board per 1U (an OAM is 168 cm2) and ~6–7.5 kW per tray |
| Tray fixed cost (USD, excl. accelerators and memory) | 3,000 | 6,000 | 12,000 | [estimate] C14: chassis + fans + BMC + board + cooling + power share; high includes a host CPU |
| Tray fixed power (W, excl. accelerators) | 150 | 400 | 900 | [estimate]: fans, BMC, NIC/retimers; high includes 2 x 300 W Grace (H1) |
| Liquid cooling, in-rack ($/kW) | 250 | 370 | 500 | C1 ($369/kW), C4 ($300–500/kW); add CDU $130–240/kW if in-rack (C3) |
| Facility cooling plant ($/kW) | air 1,500 / liquid 3,000 | air 1,750 / liquid 4,000 | air 2,000 / liquid 5,200 | C6; note C8 (whole-facility premium may be ~0) |
| Rack fixed cost (USD) | 5,000 | 15,000 | 40,000 | air: enclosure $1.6–2.6k + PDUs $3–12k; liquid: ORv3/MGX rack + busbar + 6–8 power shelves ($24–64k at C11) [estimate]; NVL72 non-compute content < ~$400k incl. NVLink spine |
| Power shelf | 33 kW per 1 OU, 6 x 5.5 kW, 27.5 kW at N+1; $4–8k [estimate] | | | L9, C11 |
| Rack power budget, air | 20 (room air) | 45 (close-coupled / rear door) | 62 (shipping Gaudi 3 air POD) | AL1, A11 |
| Rack power budget, liquid | 120 | 135 | 155 (peak) | L4 |
| Usable U per rack | air 42U rack: 36–38U for IT (2–4U ToR switches; zero-U PDUs) | liquid 48U MGX: 18 compute + 9 switch + 6–8 shelves = 33–35U used, 27 trays | ORv3 48 OU: ~40 OU for IT after 2–3 power shelves | L3 |

### Conflicts flagged

- GB300 NVL72 rack power: 135 kW TDP / 155 kW peak (Lenovo) vs up to 142 kW (NVIDIA RA) vs 140 kW (Gigabyte).
- DGX B300 power: ~14 kW (product page) vs 14.5 kW busbar / 15.1 kW PSU, 15 kW max (user guide).
- Busbar: Lenovo lists 1,400 A for a 135 kW rack (2,700 A at 50 V); likely per segment (L15).
- Morgan Stanley per-tray cooling: $2,260 (GB300) vs $2,660 (Rubin) mixed up across outlets (C2).
- Liquid premium: plant-only ~2x (Terrapin) vs near parity for whole facility (Schneider 2020) (C8).
- Cerebras CS-3 height 15U vs 16U; Tenstorrent Galaxy price $110k vs $160k; Galaxy max power 12 kW vs configurable 14.5 kW.
- Supermicro DLC-2 heat capture 95 % (datasheet) vs 98 % (press).
- Not found in public sources this pass: B200/B300 package outline in mm, SXM module board footprint, power-shelf and PDU prices, Trn2 rack kW. These are estimates above or left open.
