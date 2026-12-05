# Anchor: Tenstorrent Galaxy (32 × Wormhole, Ethernet mesh) running Llama-3.3-70B, against our step model

2026-12-04, session 4. Source numbers: docs/lit/F_chassis_overheads.md row L12 (tt-metal published performance:
14.0 ms per token at batch 1 and nearly the same at batch 32; weights about 55 GB in bfp8 and bfp4, i.e. about 0.78 bytes
per parameter) `[measured, vendor-published]`.

**Model run** `[model]` model/gpu_step.py at the EXP01 fit with the EXP03 overhead scaling (Llama hidden 8,192 gives
×1.08 on fixed overheads). Device: 32 chips, each 288 GB/s GDDR6, 12 GB, about 262 TFLOPS FP8, 50 GB/s per mesh link
`[vendor spec / estimate]`. Tensor-parallel 32, batch 1, context 2k.

| Setting | FP8 weights (1.0 B) | FP4 weights (0.56 B) | Interpolated to 0.78 B |
|---|---|---|---|
| GPU-equal overheads (53 µs per layer, 1× collectives) | 17.9 ms | 13.6 ms | **≈ 15.7 ms** |
| Design case (20 µs per layer) | 15.0 ms | 10.7 ms | **≈ 12.8 ms** |
| GPU-equal, 1.43× collectives | 18.9 ms | 14.7 ms | ≈ 16.8 ms |
| GPU-equal, memory efficiency 0.60 | 20.6 ms | 15.2 ms | ≈ 17.9 ms |
| **Measured** | | | **14.0 ms** |

**Reading.** At GPU-equal settings the model charges 88 µs of non-bandwidth time per layer: 53 µs × 1.08 per layer
plus two all-reduces of about 15 µs. That matches the 80–100 µs per layer the literature subagent derived for Galaxy.
(Its "about twice the GPU's 53 µs" compared Galaxy's all-in non-bandwidth time with our per-layer term alone.) The
only shipping many-small-chip Ethernet system therefore sits between our design case and the GPU-equal setting,
nearer GPU-equal. The design case (20 µs) is better than anything shipping on such a fabric, and the "optimistic" case
(5 µs, 0.5× collectives) is below the sourced low of 8 µs per layer, which only all-on-chip-SRAM systems reach.
**Consequence:** GPU-equal overheads is the defensible headline setting for the chassis. The design case is a
stretch that assumes a decode ASIC with better software than Tenstorrent's today.

Caveats: batch 1, short context; the device's attained memory efficiency is unknown (0.6–0.76 bracket shown); the
precision mix is approximate.
