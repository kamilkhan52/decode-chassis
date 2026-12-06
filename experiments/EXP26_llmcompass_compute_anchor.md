# EXP26 — can LLMCompass anchor contemporary compute die area and power?

Preregistered 2026-12-06 04:26 PT, Codex fallback, Plan G3. No simulator cases
have been run. The checkout and source inspection precede the run.

## Rule

Test the unedited LLMCompass area model on one physical GH100 die and the two
physical compute dies in one HGX B300 GPU package. Compare with 814 mm²
[NVIDIA Hopper whitepaper, Table 3] and about 1,600 mm² for the two B300 dies
[OCP thermal whitepaper, PDF p. 74, reported silicon area]. Do not compare
against package substrate or HBM area. Use the physical rather than enabled
core count for area. Use shipping SXM peak dense FP8 for throughput divided
by area. No fit to either outline and no residual added to make a match.

Admit a whole-die estimate only when both targets are within ±20% in the
central transfer and each fixed process and I/O stress, have the right
physical scope, and no essential area uses geometry with unknown bounds.
A component estimate needs independent component area in the same scope.
B300 is diagnostic wherever only proxy geometry is available. Published
legacy Figure 6 cases are build controls, with separate covered-component
and whole-outline denominators. They supply no fit.

Power needs an upstream workload-active prediction with identified die, HBM,
links, module and board scope and agreement within ±20% of same-workload,
scope-matched measured active power on both targets. A module TDP is a
separate ceiling check with its SKU identified. If the pinned code has no
active-power model, record the field as unavailable. Use public steady FP8
GEMM power where available as an external module diagnostic. The same test
needs compute-rail measurements to admit a compute-only energy coefficient.
Admission for manufacturing cost needs public matching cost data. Prices of
servers or rented GPUs cannot validate bare die cost.

On any failed or untested admission, carry forward the analytic chassis
ranges of 2.5–5.3 dense FP8 TFLOP/s/mm² for the tensor and local SRAM model
and 0.18–0.30 W per dense FP8 TFLOP/s for compute only
[estimate, `data/chassis_inputs_v3.yaml`]. Keep the established search and
GPU-serving results frozen.

## Frozen construction

- Pin LLMCompass `2e015fd2ee750e6cad8d7152df52551e5b41ef20` and its
  `ttm-cas` submodule `d98ac0586faaf63f8f4eac94aa7cd50f37421c1f`.
  Run the public Python area functions outside their checkout. Reproduce the
  GA100 and MI210 Figure 6 data path against its CSV, and record disagreements
  with the published figure or paper. The checkout has no build step for
  those functions beyond compiling/importing Python and installing NumPy.
- Use the native 5 nm table as the closest process proxy to TSMC 4N/4NP.
  The 6 nm native table is a one-factor sensitivity. For H100 use 144 SMs,
  four partitions per SM, 128 FP32, 64 INT32 and 64 FP64 logical lanes per
  SM, 256 KiB unified L1 and shared store and 256 KiB of registers per SM,
  60 MiB physical L2, six physical 1024-bit HBM sites and 18 NVLink 4
  links. Use 16 PCIe 5 lanes separately because the stock I/O API has
  only one fabric slot. Its 16 × 32 FP16 array per partition represents
  512 MAC/cycle, inferred from NVIDIA Hopper whitepaper Table 3 rates.
  This is a unit-count proxy for area. Hopper FP8 packing is outside the area
  function. Use the four-port register proxy inherited from GA100.
- For B300 use two symmetric dies with 80 physical SMs each, four HBM
  interfaces and nine external NVLinks each, and equal shares of 16
  PCIe lanes. Use 128 FP32 and 128 INT32 logical lanes per SM from the
  four shared blocks of the Blackwell Ultra SM drawing. Price integer and
  floating lanes independently in the API, which can overcount shared
  circuits. Assume one FP64 lane per partition as a small area proxy.
  Use 256 KiB L1/shared and 256 KiB registers per SM, and model the
  additional 256 KiB tensor memory as its own SRAM block using the upstream
  SRAM function. Use 63 MiB L2 per die from GB200's usable package cache
  as a proxy because public B300 physical capacity is missing. Use a
  32 × 32 FP16 array per partition as a 1,024-MAC/cycle area proxy
  (consistent in order of magnitude with roughly 2.25 PFLOP/s BF16 on the
  package). Test a Hopper-sized 16 × 32 array as a one-factor sensitivity.
  Blackwell's dual-die bridge, special-function and decompression engines,
  and shared datapath geometry have no direct representation. Leave their
  areas unallocated and report the residual.
- The area API supports HBM2e and NVLink 4, so use them as fixed-width
  HBM3/HBM3e and Blackwell NVLink 5 proxies. Use PCIe 5 for B300 PCIe 6.
  Multiply the HBM and off-die link PHY and controller areas, including
  PCIe, jointly by 0.75 and 1.25 as one-factor diagnostics on each target.
  Keep central 1.00. These multipliers are sensitivities, not physical
  coverage for missing blocks.
- Check module-cap / rated dense FP8 separately from measured steady
  GEMM module watts / steady attained dense FP8. NVIDIA's H100 SXM
  ceiling is 700 W. Use NVIDIA Blackwell Ultra datasheet p. 5 HGX B300
  column at 1,100 W and 4,500 dense FP8 TFLOP/s per GPU as the primary
  B300 comparison, with OEM configurations cited where available. Keep
  1,400 W as a separate reference from the rack GPU. Recompute the archived
  B300 cap residual at both cap values holding its three original
  non-compute subtractions fixed (256 W HBM, 48 W HBM PHY and 72 W NVLink).
  This isolates the cap assumption. It cannot identify active compute power,
  include unaccounted costs such as voltage regulation, or justify an
  updated envelope. Keep the public B300 datasheet's 7.7 TB/s per GPU
  specific to its stated configuration for future SKU checks.
- Budget one local niced CPU process, under one CPU-hour and zero GPU time.
  Archive machine-readable input scopes, configurations, results and a rerun
  command. Repeat deterministically. This is a fixed calibration with
  sensitivity cases.

## Result (2026-12-06 08:37 PT, Claude)

Run: `python3 -B tools/exp26_llmcompass_area.py` → `results/EXP26/analysis.json`. Pinned commits confirmed
(`2e015fd`, submodule `d98ac05`), checkout clean, upstream functions imported unedited from outside the
checkout. Well under one CPU-minute, zero GPU. Repeat run is identical.

**Build control (Figure 6 data path).** A100: 826.8 mm² simulated versus 822.7 mm² whole outline (+0.5%) and
782.7 mm² covered components (+5.6%). MI210: 666.2 versus 720.0 (−7.5%) and 716.0 (−7.0%). The data path
reproduces the published comparison [sim, LLMCompass; paper real-hardware CSV].

**H100 (one GH100 die, 814 mm²).** Central 768.1 mm² (−5.6%). 6 nm table 894.6 (+9.9%). Interface ×0.75 736.5
(−9.5%), ×1.25 799.6 (−1.8%). Every case is within ±20%. Split (central): SM cores 491 mm² (of which tensor
arrays 54, core-local SRAM 72), L2 105, crossbar 46, HBM PHY and controller 87, NVLink 29, PCIe 11.

**B300 (two dies, ~1,600 mm²).** Central 1,077 mm² (−32.7%). 6 nm 1,246 (−22.1%), interface ×0.75 1,038
(−35.1%), ×1.25 1,116 (−30.3%), Hopper-sized 16×32 array 1,017 (−36.4%). Every case misses the ±20% gate.
About 520 mm² is unallocated: the dual-die bridge, decompression and special-function engines, and any
physical L2 above the proxy are not represented. B300 was diagnostic by rule in any case.

**Area admission: not admitted.** The rule needs both targets within ±20% in every case, the right scope and
no essential geometry with unknown bounds. B300 fails on error and on geometry. H100's pass is close to the
model's own A100 construction (same vendor and SM organisation), so it shows interpolation, not transfer to a
new die. No component admission: no independent public component areas in the same scope exist for either die.

**Diagnostic density (not admitted).** Dense FP8 per measured whole die: H100 2.43, B300 2.81 TFLOP/s/mm².
Per LLMCompass SM-core area, H100 is 1,979 / 491 = 4.0 TFLOP/s/mm², inside the carried-forward 2.5–5.3 range
for tensor plus local SRAM. LLMCompass's tensor arrays plus core-local SRAM alone give 15.7 (H100) and 16.1
(B300), because its FP16 FPU transistor proxy omits the operand delivery, scheduling and register paths
that a tensor unit needs. That narrow scope is not comparable to our row. Our chassis row adds 40–90 mm²
of base area and the I/O separately.

**Power: unavailable.** The pinned code has no active-power or energy model (no power code in
`hardware_model`, `software_model` or `cost_model`). Cap-residual diagnostic with the three archived
subtractions held fixed: at 1,100 W (HGX B300 datasheet) 724 W / 4,500 TFLOP/s = 0.161 W per dense FP8
TFLOP/s; at 1,400 W, 1,024 W gives 0.228. The 1,100 W value lies below our favourable end (0.18). This
cannot set an envelope, because a cap is not active power and VR, leakage and the unsubtracted
blocks are unknown. It does say that 0.18–0.30 is not optimistic for the chassis, given B300's own
datasheet configuration.

**Carry forward unchanged:** 2.5–5.3 dense FP8 TFLOP/s/mm² and 0.18–0.30 W per dense FP8 TFLOP/s
[estimate, `data/chassis_inputs_v3.yaml`]. No search or serving result changes.

**Falsification note.** The analytic area envelope would have been in trouble if LLMCompass had put H100's
SM-core density far outside 2.5–5.3. It did not (4.0), but it is not admitted, so this is consistency only.
