# AISim with a chassis timing provider (Plan 4.2)

AISim prices every forward pass from NVIDIA's measured operation tables, which exist only for GPUs. The installed runtime
accepts only its own providers (`aic`, `afd`, `fixed`, `polynomial`); `crates/core/src/python.rs` rejects any other
external provider name. So a chassis needs a small source change.

## What we changed (branch `decode-chassis-table`, not upstream)
* Base: ai-dynamo/aisim commit `b7bd9b98` (2026-11-30, the last main commit before the 0.15.0.dev20261201 nightly that
  EXP12 used on Cashew). Clone: `ext/aisim-chassis` (git-ignored). The full diff is kept in the repo as
  `patches/aisim_b7bd9b98_chassis_table.patch` (apply with `git apply` on that commit).
* `crates/core/src/chassis_table.rs` (new): `ChassisTableTimingModel`, a `TimingModel` whose decode step time is bilinear in
  running batch and mean context length from a table, clamped at the table's edges (never extrapolated), plus a linear
  prefill term (unused for decode-only roles). Two unit tests.
* `crates/core/src/python.rs`, `resolve_role_timing`: provider name `chassis_table` builds that model from the role's
  timing config; it requires an explicit KV capacity (the chassis has no GPU memory model).
* Python: `config/engine.py` accepts `timing.type: chassis_table` with `chassis_table_path`; `compiler.py` lowers it to the
  native external provider. Capacity must be `type: fixed`.

## How the table is made
`tools/chassis_timing_table.py DESIGN OUT.json` picks the layout our model uses for the workload at the per-user speed
target without MTP, then tabulates one replica's step time (`model/gpu_step.py step_time`, evaluator reference setting)
over batch 1 … 1.3 × max batch and context 256 … 135k. It also writes the replica's KV capacity in tokens. One AISim decode
replica = one chassis replica (attention-DP 1, tensor 1 in AISim's bookkeeping; the chip-level parallelism is inside the
table).

## Synchronous attention groups for linear KV work (EXP20)

An optional `grouped_attention` object enables group-wide iteration pricing. The replay represents each attention
group with one AISim scheduling rank and gives it its share of the frozen KV capacity, rounded down to complete
cache blocks. The chassis keeps one shared expert pass. Each group keeps its sequence assignments across decode steps.
Every group waits for the same forward pass to finish.

The table still prices the total scheduled batch at its batch-weighted context length. When `charge_skew` is enabled,
the provider adds `ms_per_kv_token × (largest group KV total − mean group KV total)`. Idle groups count in the mean.
EXP20 derives the coefficient from the frozen Qwen3 FP8 table: the per-replica slope in milliseconds per context token
per sequence, times the group count. It verifies linearity throughout the table before replay. The balanced control
uses the same groups and capacity with the extra charge set to zero. Configurations without this option keep the
original table behavior.

This timing option covers decode-only passes with one output token per sequence, linear KV work, and zero overlap
between the original step components. Expert routing, projections and inter-chip traffic retain the replica-wide
model. See `experiments/EXP20_qwen3_attention_group_replay.md`.

## Build
`cd ext/aisim-chassis && CARGO_BUILD_JOBS=2 nice uv sync --project python/aisim --python 3.12` (Rust from `~/.cargo`);
the CLI is then `ext/aisim-chassis/python/aisim/.venv/bin/aisim`. `tools/exp13_replay.py` drives the runs.
After editing the Rust provider, rerun the command with `--reinstall-package aisim` to rebuild the editable extension.

## Limits
* No MTP on the chassis side (the table has no draft passes); compare against GPU runs without MTP.
* Mixed prefill + decode passes on a chassis role would be priced as separate passes; we only use disaggregated mode.
* Interpolation error depends on the grid; EXP13 part A checks it.
