# Draft 10 review: Section 5.6, Summary and 5.4 additions, Appendix B E70–E73 (2026-12-15)

All table values and other numbers match the sources.

1. **Major, 5.6 E72.** "1.21 at the GPU's own efficiency, 1.09 on the network check" mislabels the legs: 1.21 is central, 1.09 is the GPU-efficiency leg. "Falls to 0.62–0.65" is the network leg only. With drafts, the central leg *rises* to 1.30–1.38. Fix: "(1.21 centrally, 1.09 with the network at the GPU's own collective efficiency); with drafts on both sides the network leg falls to 0.62–0.65 (central 1.30–1.38)".

2. **Major, 5.6 Reading.** "Worth up to about 15 % per dollar" overstates what the host alone is worth. The host alone gives +7–10 % (E71: 0.930 → 0.997–1.027). The +14–16 % (E73) also shares an enclosure and is measured against the N-host group; the torus ×4 at 0.945 is only +5 % over one box. Fix: "is worth about 7–10 % per dollar at mid inputs (E71), up to about 16 % when four trays also share one enclosure (E73 sensitivity)".

3. **Major, 5.6 E71 parity.** The 0.93–1.03 is on the unpackaged basis, and its low end comes from giving the B300 a leaner host. Packaged, the single torus is 0.899 and four trays sharing one host reach 0.945. Fix: "…the HBM3E 9-chip torus comes to about parity before packaging (1.00 with a real PCIe root; 0.93–0.99 if the B300 is also bought with a lean host; not replayed); with E73's packaging, four trays sharing one host reach 0.95."

4. **Major (CXL reader), 5.6 E71.** "CXL Type-3 devices, each with LPDDR5X or GDDR7". E71's method says the devices must present as Type-2 accelerators to exchange data without a host, and the grid covered LPDDR5X only. Fix: "Many CXL memory devices with a compute die (presenting as Type-2 accelerators so they can exchange data without a host), each with LPDDR5X, …".

5. **Major (consistency), 5.4.** "Four 10U chassis fit a 48U rack … 0.21–0.27×" and the E73 sentence directly after it ("nine 4U … 0.37×") now disagree. Fix: begin the old sentence with "On the earlier 10U assumption," and add to the new one: "(this supersedes the 10U figure; HBM3E torus, four-workload mean)".

6. **Minor, 2.2/2.4/Summary.** "A chassis is one 10U enclosure" and "in the same 10U" now look contradicted. They are not (the liquid B300 is also 4U). Add to 2.2: "E73 later sized the leaders at 4U liquid, the same as a liquid HGX B300, so per-box ratios stand; per rack see 5.6." In the Summary, after "but 4U", add "(as is a liquid B300)".

7. **Minor, Summary.** "Too hot for air" is true only at the mid air limit. Fix: "too hot for air at the mid 1.2 kW limit".

8. **Minor, table.** The "(air …)" note sits only in the torus cell, but air at the favourable corner applies to all four leaders (9.25–11.25U). Fix: give each leader's cell as "4U (air only at the favourable corner, 9–11U)".

9. **Minor, caption and 5.6.** The GB300 ÷ B300 ratio is measured only on R1. Fix: "E41's GB300 ÷ B300 ratio (measured on R1, modelled elsewhere; Llama floored at 1.00)". After 0.76–0.85, add "(Qwen3 factors applied to all four workloads)".

Appendix B rows E70–E73: accurate.

**Verdict: revise** (items 1–5; all are text fixes, and no number needs recomputing).
