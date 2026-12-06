# Serial memory attach evidence for EXP23

Accessed 2026-12-06. Two extraction paths were used where the vendor supplied a PDF: Poppler
layout text and a separate visual reading of the rendered page, with block diagrams or arithmetic
as cross-checks. For Astera's ordering data and Marvell's preview, the second path uses a separate
vendor document and reconstructs the port and slot arithmetic. Both passes were made by this
worker. No independent agent or hardware measurement reviewed this evidence.

| Source | Text or table extraction | Visual or independent document extraction | Use in EXP23 |
|---|---|---|---|
| [Astera Leo portfolio brief](https://www.asteralabs.com/wp-content/uploads/2025/05/Leo_CXL_Smart_Memory_Controllers_Portfolio_Brief.pdf), PDF p. 2 (May 2025) | Host CXL 1.1/2.0 up to PCIe 5 x16, up to DDR5-5600, four RDIMMs on the card. | Right-hand block diagram shows the x16 case as one controller with four slots. The dual x8 example divides the same endpoint lanes between two hosts. [A1000-1254AB](https://www.asteralabs.com/product-details/a1000-1254ab/) confirms x16 at 32 GT/s, four slots and 2 TB max. [Ordering table](https://www.asteralabs.com/products/leo--smart-memory-controllers/) says two channels, two DIMMs/channel and 27 × 27 mm package. The [vendor solution page](https://www.asteralabs.com/solutions/general-purpose-servers/memory-expansion/) gives 89.6 GB/s, consistent with two DDR5-5600 channels at eight payload bytes per transfer and above the PCIe link ceiling. | Two channels, up to four RDIMMs, 729 mm² package. 64 GB/s raw read-direction link, before overhead. 2DPC speed is a sensitivity because the published maximum lacks a population-specific rate. |
| [Astera Leo ordering table](https://www.asteralabs.com/products/leo--smart-memory-controllers/) and [September 2026 launch](https://ir.asteralabs.com/news-releases/news-release-details/astera-labs-bolsters-leo-smart-memory-controller-family-agentic) | Four DDR5 channels, two slots/channel, DDR5-6400 maximum, 25 × 49 mm package and CXL 3.2 for CM61654LE. | A2000's eight DDR5 slots match four-by-two. The launch describes four independent memory interfaces and one x16 or two x8 on the PCIe 6 host side. | 4 × 1DPC supplies 204.8 GB/s raw DRAM per endpoint. The Gen6 host side can carry at most 128 GB/s in one direction. 1,225 mm² package, distinct from silicon die area. This is a model of an announced controller, with no production read-rate anchor. |
| [Marvell Structera announcement](https://www.marvell.com/company/newsroom/marvell-structera-x-cxl-3-2-memory-expanders-ai-inference.html) and [current parts](https://www.marvell.com/products/cxl.html) | October 2026 announcement gives six DDR5 channels/twelve slots for X 3506, PCIe 6 x16 and Q1 2027 samples. | Six channels × two slots matches twelve. PCI-SIG's direction convention makes Marvell's 256 GB/s host figure a duplex ceiling. The separately listed X 2504 ships as a four-channel Gen5 part (one x16 or two x8). | A larger DDR fanout does not increase single-port bandwidth. X 3506 is corroboration and a future candidate. The frozen Gen6 chassis uses the documented four-channel Leo 2 topology. |
| [Microchip SMC 1000 sell sheet](https://ww1.microchip.com/downloads/en/DeviceDoc/00003152B.pdf), pp. 1–2 | 17 × 17 mm package. The chip-down variant can drive two dual-rank DDR4 RDIMMs through one DDR channel. The on-module variant drives one DDIMM. | The p. 2 block diagrams show the same x8 host port with either a shared channel to RDIMMs or a distinct on-module arrangement. The chip-down diagram labels 8 × 25.6 Gb/s host and 72 DDR4 bits including checks, up to 3,200 MT/s. [Launch](https://www.microchip.com/en-us/about/news-releases/products/microchip-enters-memory-infrastructure-market-with-serial-memory) claims less than 4 ns extra versus a DDR controller with LRDIMM. | An OMI buffer size anchor and a related latency floor. This 25G part is distinct from the IBM 32G host case. The model uses one buffer per OMI DDIMM and no second channel credit. The chip-only price and power are unpublished. |
| [IBM Power10 Redbook](https://www.redbooks.ibm.com/redpapers/pdfs/redp5675.pdf), PDF pp. 67 and 115–116 | One x8 32 GT/s OMI link per buffered DDIMM. Table 2-19 gives DDR4-3200 and 25.6 GB/s for 16/32/64 GB parts. Footnote excludes DDR5 at 16 GB. | The rendered table and printed footnotes distinguish DDR4 and DDR5 and confirm 25.6 GB/s for the chosen 16 GB DDR4 DDIMM. Sixteen × 25.6 = 409.6 GB/s DRAM, consistent with the [E1080 quick-start guide](https://www.ibm.com/support/pages/system/files/inline-files/Power10_Performance_Quick_Start_Guides.pdf#page=2) for its 32/64 GB configurations. [IBM Hot Chips slide 5](https://www.hc32.hotchips.org/assets/program/conference/day1/HotChips2020_Server_Processors_IBM_Starke_POWER10_v33.pdf#page=5) shows two groups of 64 OMI lanes and claims less than 10 ns extra versus direct DDR. | 25.6 GB/s of raw DDR payload bytes per link, 32 GB/s raw serial per direction. The 16 GB DDR4 module is real. Twelve ports on our compute die and its timing and costs remain modeled. |
| [OpenCAPI 32 Gb/s PHY](https://computeexpresslink.org/wp-content/uploads/2024/02/OpenCAPI-4.0-32G_PHY_Signal_Spec_1.0_16NOV2020.pdf#page=41), Appendix A | The Power10 appendix targets 5–6 pJ/bit at 32 Gb/s for 1 TX + 1 RX + PLL. It gives 17 unit intervals for each local PHY direction. | Visual read checks both clauses and units. The independent arithmetic is 34/32 GHz ≈ 1.06 ns for the two local PHY crossings, distinct from loaded memory RTT. At 5.5 pJ/bit an x8 host port costs 1.408 W for the complete local PHY before protocol. | OMI host 5/5.5/7 pJ/bit and added latency 4/10/30 ns. IBM's target is for its host PHY, not a simultaneous measurement on both ends. |
| [PCI-SIG FAQ](https://pcisig.com/faq?page=3) and [CXL 4.0 introduction](https://computeexpresslink.org/wp-content/uploads/2026/02/CXL-Specification_rev4p0_ver1p0_2026February26_clean_evalcopy_v2.pdf#page=72) | Gen5/6 x16 advertised at 128/256 GB/s aggregate over both directions. CXL 4.0 runs 128 GT/s on PCIe 7.0. | Independent rate calculation 16 × (32/64/128) Gb/s ÷ 8 yields 64/128/256 GB/s **in one direction**. [Cadence white paper](https://www.cadence.com/content/dam/cadence-www/global/en_US/documents/tools/silicon-solutions/building-ai-factories-with-ip-solutions-wp.pdf.html), Table 5, explicitly sums RX plus TX. | No double counting duplex rate, ECC bits, flit framing or encoding. Gen7 is an arithmetic link-only bound with the same memory channels, no assumed procurement. |

## Inputs that still need a hardware anchor

- **Attained link rate and latency.** Melody Table 1 measured a two-DDR5-channel x16 CXL ASIC at 52 GB/s
  read bandwidth and 239 ns idle latency, rising to 333 ns in its loaded setup. Socket-local DDR5 was
  114 ns on one testbed; 191–212 ns describes the remote-socket DDR5 rows, separate from the CXL device. The chassis uses
  114 ns as a reference and an added 77/125/219 ns as sensitivity. It uses 52/64 = 81.25% at Gen5 and
  an estimated 65–92% across Gen6 scenarios. The paper anonymizes the CXL device, so 52 GB/s is a
  class-level calibration point. Each stage's minimum constrains throughput, so DRAM efficiency
  and the link fraction are applied once, separately. [Melody, Table 1 and §3.1](https://people.cs.vt.edu/~jinshu/docs/papers/Melody_ASPLOS.pdf).
- **Host PHY area and shoreline.** Power10's Hot Chips die image reports 602 mm² and places 64 OMI
  lanes on each side. Using the aspect ratio of the printed die image and estimating the length
  of the labelled lane column gives roughly 12–14 mm for 64 lanes, or about 0.19–0.22 mm/lane.
  The column extent is an image estimate. An OCP Gen5 reference gives 0.22 Tb/s/mm and 0.1 Tb/s/mm²,
  equivalent to about 0.15 mm and 0.32 mm² per 32 Gb/s lane under the stated raw-rate convention.
  The PHY area and edge in the input are proxies. The host protocol and buffering area are charged
  separately. [IBM Hot Chips slide 5](https://www.hc32.hotchips.org/assets/program/conference/day1/HotChips2020_Server_Processors_IBM_Starke_POWER10_v33.pdf#page=5),
  [OCP slide, PCIe Gen5 row](https://events.meptec.org/wp-content/uploads/Road/2021/RoadtoChiplets2021Bapi_Vinnakota.pdf#page=20),
  [IEEE 802 112G survey, p. 7](https://www.ieee802.org/3/df/public/22_11/prli_3df_01_2211.pdf#page=7).
- **Host PHY power.** The OCP reference gives 7 pJ/bit for Gen5 and Choi et al. report 4.6 pJ/bit
  for a 64 Gb/s Gen6/CXL 3.0 transceiver on Intel 3. Gen5's high value brackets the older 10 nm
  PCIe5 estimate reported by Sahay, while Gen6's central and high move above the silicon result
  for implementation uncertainty. None includes our host protocol logic, remote endpoint or optional
  retimers. The model is direct chip-to-buffer on a short board. It estimates host PHY power from
  raw Gbps × pJ/bit for a local TX/RX pair, then adds host protocol power and the all-in buffer
  power separately. [Choi et al., VLSI 2024](https://doi.org/10.1109/VLSITechnologyandCir46783.2024.10631462),
  [VLSI accepted paper list, p. 17](https://archive.vlsisymposium.org/24web/wp-content/uploads/2024/04/AcceptPapers-Web.pdf#page=17),
  [Sahay dissertation, Table 6.1](https://users.ece.cmu.edu/~jhoe/distribution/2026/sahay.pdf#page=120).
- **Endpoint power and price.** Public documents give package dimensions, but no chip-only TDP or
  public ASP. The 10–30 W Gen5 and 15–40 W Gen6 brackets are engineering estimates informed by the 25–40 W E3.S form-factor
  cooling classes, with headroom for memory and uncertainty when scaling from x8 to x16. These are deliberately broad
  modeled chip loads, not Leo measurements. OMI's 3–9 W assumes a shorter x8 PHY plus one DDR
  PHY and control. Gen5 price uses the project's roughly $60 chip-cost anchor as a low bound,
  with $150 midpoint for a board-down endpoint chip. Gen6 uses a larger package and more
  channels ($80/$225/$500). OMI uses $30/$75/$175. Module PCB keeps the existing DIMM footprint
  as a common estimate and charges breakout/routing separately. Use the v3 RDIMM $/GB proxy for
  the DRAM share on both sides to isolate the attachment; an IBM spare-module quote would include
  the buffer already. [SNIA SFF-TA-1008 Table 6-2](https://members.snia.org/document/dl/26716#page=32),
  [SMART Modular E3.S product table](https://www.smartm.com/product/cmm-cxl-memory-module-e3s),
  [project pricing evidence](../data/memory_cost_inputs.yaml). Price ranges are estimates, with no
  purchased card or exclusive vendor information.

The machine-readable implementation envelope is [data/serial_memory_attach.yaml](../data/serial_memory_attach.yaml).
The earlier EXP14 envelope stays frozen. The archived generic `pcie_cxl_phy_energy` row refers to an
end-to-end estimate, while EXP23 prices each physical side in a different line item.
