"""Search track S1 evaluator, system level (v1 2026-12-04 session 5; v2 2026-12-05 session 7). Design: docs/S1_evaluator_design.md.

OpenEvolve calls `evaluate(program_path)`. The candidate program's `design()` returns a dict describing a decode
chassis built from contemporary parts:

    {"memory": "gddr7" | "lpddr5x" | "ddr5_rdimm" | "socamm2",
     "pin_rate_gbps": float,          # per data pin (DDR5: MT/s / 1000); must lie inside the sourced envelope
     "units_per_chip": int,           # x32 GDDR7 devices, x16 LPDDR5X channels, RDIMM channels or SOCAMM2 modules
     "capacity_gb_per_unit": float,   # must be one of the memory type's buildable capacities
     "flop_per_byte": float,          # FP8 FLOP/s per byte/s of the chip's memory bandwidth (10..2000)
     "serdes_lanes": int,             # 112G scale-up lanes per chip (1..64)
     "chips": int,                    # chips in the 10U, 14 kW box (1..256)
     "fabric": "switch" | "torus2d" | "mesh2d" | "fullmesh_groups",  # EXP37, optional
     # optional (v3, 2026-12-05 session 8): a second, commodity memory type on every chip that holds the KV cache,
     "second_memory": {"memory", "pin_rate_gbps", "units_per_chip", "capacity_gb_per_unit"},
     "placement": "kv" | "latent"}    # "latent": DeepSeek-V3.2's index keys stay with the weights (default "kv")

With a second memory the first holds the weights only; the step model reads weights from the first and the KV cache
from the second, in sequence (kernels do not overlap), and flop_per_byte refers to the sum of both bandwidths.

Everything else (die area, shoreline, cost, power, board area, bandwidth, the parallel layout and the step time) is
derived by model/chassis.py from data/chassis_inputs_v3.yaml, whose values the test suite pins inside
data/tech_envelope.yaml. The candidate cannot declare a cost, a power or a bandwidth.

Score (combined_score): geometric mean over the SEARCH workloads of
    (chassis decode tokens/s per dollar of 4-year cost) / (HGX B300's)
at 35 tok/s per user, 8k in / 1k out (v2: plus DeepSeek-V3.2 at 128k in), in the *reference* setting (53 us per layer at DeepSeek's width, collective
latency as NVLink, memory efficiency 0.62), MTP for DeepSeek on both sides. The GPU side is the better of the measured
B300 frontier and the calibrated model raised by DeepSeek's measured / model factor (GPU-favourable, as EXP03).
Any failure or out-of-envelope value scores 0.0. v2 power-provisioning rule: a design must also stay within 14 kW with
every energy input at its unfavourable value (scored at mid inputs).

v5 (2026-12-06, EXP29): the independent package review's corrections C1-C6 for the custom DRAM die on the standard
package (search/device.py: whole UCIe-S modules at link_rate_gts 16 or 24, bump-to-bump reach to assigned port windows,
aspect <= 2.5, raw-bit link energy with idle lanes and standby, a large-substrate premium); tests test_v5_* in
tests/test_envelope_rules.py.

v4.2 (2026-12-05, session 10; one test per envelope coupled rule in tests/test_envelope_rules.py): per-package power
<= 1,400 W at unfavourable energy inputs; a custom DRAM die on an advanced package drives at most 3.2 Tb/s/mm (DRAM-process
link); ring-0 DRAM dies cannot face the logic die's SerDes or second-memory edge; held-out pre-2025 DRAM prices.

`heldout(design)` re-scores a design on workloads, speeds and prices the search never sees (S3).
MAP-Elites features: capacity_bin (log capacity per chassis) and cost_bw_bin (log $ per GB/s of chassis bandwidth).
"""
from __future__ import annotations

import copy
import functools
import json
import math
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

ISL, OSL = 8192, 1024
PER_KW_4YR = 3364 + 2933      # USD per kW over 4 years: electricity + facility (EXP02/EXP03 [estimate])
GPU_KW = 14.0
# Cases: (model, precision, tok/s per user[, input context]); the input context defaults to ISL (8k).
# v2 (2026-12-05, session 7): DeepSeek-V3.2 (sparse attention) at 128k joins the search set (EXP08: the one workload
# where resident bytes are not all read every step); V3.2 at 64k and dense R1 at 128k are held out.
SEARCH = [("deepseek_v3", "fp4", 35), ("qwen3_235b", "fp8", 35), ("llama31_70b", "fp8", 35),
          ("deepseek_v32", "fp4", 35, 131072)]
SEARCH_V1 = SEARCH[:3]
HELDOUT = [("kimi_k2", "int4", 35), ("qwen35_397b", "fp4", 35), ("gpt_oss_120b", "mxfp4", 35),
           ("deepseek_v3", "fp4", 20), ("deepseek_v3", "fp4", 75),
           ("deepseek_v32", "fp4", 35, 65536), ("deepseek_v3", "fp4", 35, 131072)]
# Held-out "launch-day attention": the chassis's decode-attention efficiency at EXP07's measured portable-kernel values
# (0.246 x 0.318 on H100, 0.51 x 0.318 on L40S); the GPU keeps its fitted TensorRT-LLM-grade value.
LAUNCH_DAY_ETA_ATTN = (0.078, 0.162)
# Power-provisioning rule (v2, Decisions 2026-12-05): the box must stay within 14 kW with every energy input
# (pJ/FLOP, pJ/bit of memory and SerDes, switch and host watts) at its unfavourable envelope value. EXP05's winners sat
# at 98 % of the cap at mid inputs and were infeasible at the unfavourable ones.
# v4.2 (2026-12-05, session 10): per-package power (envelope coupled rule "module or package power <= cooled_device_power"),
# checked with the provisioning rule's unfavourable energy inputs. 1,400 W is the envelope high (liquid-cooled, shipping:
# B300, MI355X); the air-cooled 1,000 W ceiling is reported by tools/envelope_rule_audit.py, not enforced.
COOLED_DEVICE_W = 1400.0
# Held-out pre-2025 DRAM price (envelope rule "include the pre-2025 normal as a held-out price scenario"): about
# 0.375 $/Gb against the 2026-Q4 typical 2.9 $/Gb (dram_price_usd_per_Gb_2026q4 note), applied to every memory price.
PRE2025_DRAM_SHOCK = 0.375 / 2.9
ENERGY_KEYS = re.compile(r"pj_per_bit|w_per_tflops|switch_w_per_lane|host_w")
SETTING = ("mid", 53, 1.0, 0.62)          # reference: cost scenario, us per layer, collective factor, memory eff.

# Evaluator v5.4 (EXP34, 2026-12-06): the search objective carries the busiest-attention-group serving term (EXP32 form 2,
# trace-sampled excess, beta = 1) and drops data-parallel attention layouts with fewer than GROUP_FLOOR sequences per
# group (form 3). The AISim fidelity hook stays the authority for reported numbers. False reproduces v5.3 and earlier.
SERVING_TERM = True
GROUP_FLOOR = 20.0
# The term is validated only near the Mooncake traces' lengths (mean input 9.4k and 14.0k tokens). Cases with a longer
# input (the 64k-128k sparse-attention cases) are scored without it: no trace exists at those lengths, and there the
# term cut every family alike by about 3x (EXP34 post-hoc check, results/EXP34/v54_seeds.json).
TERM_MAX_ISL = 32_768

# Evaluator v5.5 (EXP40, 2026-12-10): switched fabrics above 576 twinax pairs per 1U switch tray (GB200 NVL72's) are split
# over extra fabric trays with whole 256-lane switch chips and 10% more enclosure cost per extra tray
# (model/chassis.py paid_switch_lanes). A bound: a 2U switch box with two package rows per compute tray would cost
# nothing. False reproduces v5.4 and earlier.
SWITCH_TRAY_RULE = True

# Evaluator v5.7 (EXP43 adversarial review, finding 3, 2026-12-11): the B300 pays energy and facility on its 14 kW rating
# (GPU_KW), so the chassis pays on its provisioned power (unfavourable energy inputs, full load), not its mid-input draw.
# Symmetric and GPU-favourable. False reproduces v5.6 and earlier (chassis charged at its mid-input draw).
ENERGY_ON_PROVISIONED = True

# Evaluator v5.7 (EXP43 adversarial review, finding 5): HBM stacks and SerDes lanes share one logic-die edge. The stacks'
# adjacent edge plus the lanes' shoreline must fit the usable share (0.85) of the logic perimeter. v5.6 checked the stacks
# against the whole perimeter and the lanes only in the die-growth rule, never together. False reproduces v5.6.
JOINT_PERIMETER = True

# Evaluator v5.8 objective option (EXP69, 2026-12-13): speculative decoding on both sides for models without a shipped
# multi-token-prediction head. SPEC_ALPHA maps a model to the per-position draft acceptance used for the chassis (draft
# depths 0..3, the best wins per layout, as for DeepSeek); the B300 reference for those models is read from SPEC_CACHE
# (built by tools/exp69_refs.py with the same acceptance; never computed inside a search worker). None reproduces v5.7.
# Switched on by enable_spec() or by the environment variable DC_OBJECTIVE=spec69 (OpenEvolve workers inherit it).
SPEC_ALPHA: dict | None = None
SPEC_DEFAULT = {"qwen3_235b": 0.6, "llama31_70b": 0.708}
SPEC_CACHE = ROOT / "results" / "EXP69" / "gpu_ref_spec.json"
SPEC_DRAFTS = (0, 1, 2, 3)


def enable_spec(alpha: dict | None = None) -> None:
    global SPEC_ALPHA
    SPEC_ALPHA = dict(SPEC_DEFAULT if alpha is None else alpha)


def spec_key(model: str, prec: str, u: int, isl: int, osl: int, alpha: float) -> str:
    return f"{model}|{prec}|{u}|{isl}|{osl}|a{alpha:g}"


@functools.lru_cache(maxsize=4)
def _spec_cache(_mtime: int) -> dict:
    return json.loads(SPEC_CACHE.read_text())


def spec_reference(model: str, prec: str, u: int, scen: str, isl: int, alpha: float) -> dict:
    """HGX B300 tokens/s with drafts at `alpha` (precomputed, GPU-favourable bound) and its price."""
    from run_exp02 import GPU_PRICE
    row = _spec_cache(SPEC_CACHE.stat().st_mtime_ns)[spec_key(model, prec, u, isl, OSL, alpha)]
    return dict(tok_s=row["tok_s"], price_usd=GPU_PRICE[scen], measured=False)


def serving_params(P):
    """Chassis step parameters with the v5.4 serving term switched on (when SERVING_TERM)."""
    from dataclasses import replace
    return replace(P, skew_form="trace", group_floor=GROUP_FLOOR) if SERVING_TERM else P
CACHE = ROOT / "results" / "S1" / "gpu_ref_v2.json"   # v2: corrected measured frontier (EXP06)
MAX_SRC_BYTES = 20_000
FORBIDDEN = re.compile(r"\b(import\s+(os|sys|subprocess|socket|shutil|pathlib|requests|urllib|ctypes|importlib)|"
                       r"from\s+(os|sys|subprocess|socket|shutil|pathlib|requests|urllib|ctypes|importlib)\b|"
                       r"__import__|\beval\s*\(|\bexec\s*\(|\bopen\s*\(|\bcompile\s*\(|globals\s*\(|getattr\s*\()")

# Memory types: data bits per unit, envelope entry for the pin rate, buildable capacities per unit (GB).
MEM = {
    "gddr7": dict(bits=32, rate="gddr7_pin_rate", caps=(2, 3, 4, 6)),
    "lpddr5x": dict(bits=16, rate="lpddr5x_pin_rate", caps=(2, 4, 8, 16)),
    "ddr5_rdimm": dict(bits=64, rate="ddr5_rdimm_pin_rate_1dpc", caps=(16, 32, 64, 128), rate_scale=1e-3),
    "socamm2": dict(bits=128, rate="lpddr5x_pin_rate", caps=(96, 192, 256)),
    # v5.6 (EXP43): memory behind an interposer or fan-out package (data/chassis_inputs_v3.yaml `package` blocks)
    "hbm3e": dict(bits=1024, rate="hbm3e_pin_rate", caps=(24, 36)),
    "hbm4": dict(bits=2048, rate="hbm4_pin_rate", caps=(24, 36)),
    "gddr7_fanout": dict(bits=32, rate="gddr7_pin_rate", caps=(2, 3, 4, 6)),
}
IN_PACKAGE = ("hbm3e", "hbm4", "gddr7_fanout")
FAMILIES = ("gddr7", "lpddr5x", "ddr5_rdimm", "socamm2", "hbm3e", "hbm4", "gddr7_fanout", "custom_dram")
# v5.6: in-package memory is sold by the chip maker inside the module and carries the silicon margin. False is a
# reporting sensitivity only (tools/exp43_memory_per_chip.py).
MEMORY_MARGIN = True
LIMITS = dict(flop_per_byte=(10, 2000), serdes_lanes=(1, 64), chips=(1, 256))
RATE_CAP = {("socamm2", None): 9.6, ("gddr7", 6.0): 28.0, ("lpddr5x", 16.0): 9.6,
            ("gddr7_fanout", None): 28.0,
            # v5.6 (review 2026-12-11): the PHY area, energy and price inputs do not move with the HBM pin rate, so a
            # design may not pick it. 8.0 Gb/s = what shipping accelerators run on HBM3E (B300, MI355X: 8 TB/s over
            # 8 stacks = 7.8) and the JESD270-4 nominal for HBM4. Higher rates are a reporting sensitivity only.
            ("hbm3e", None): 8.0, ("hbm4", None): 8.0}     # v4.2, see _validate_one


def _case(c):
    """(model, prec, u, isl) from a 3- or 4-tuple."""
    return (*c, ISL) if len(c) == 3 else tuple(c)


def _case_key(model: str, u: int, isl: int) -> str:
    return f"{model}_{u}" + ("" if isl == ISL else f"_{isl // 1024}k")


def envelope() -> dict:
    """The sourced envelope by entry name (a fresh copy; parsing the YAML was most of a score's time)."""
    return copy.deepcopy(_envelope_cached((ROOT / "data" / "tech_envelope.yaml").stat().st_mtime_ns))


@functools.lru_cache(maxsize=2)
def _envelope_cached(_mtime: int) -> dict:
    import yaml
    E = yaml.safe_load((ROOT / "data" / "tech_envelope.yaml").read_text())
    return {e["name"]: e for sec, rows in E.items() if sec != "meta" for e in rows}


# ---------------------------------------------------------------- candidate loading (sandboxed, subprocess)

_RUNNER = r"""
import json, sys
src = open(sys.argv[1]).read()
ns = {"__name__": "candidate"}
exec(compile(src, "candidate", "exec"), ns)
print(json.dumps(ns["design"]()))
"""


def load_design(program_path: str, timeout: float = 20.0) -> dict:
    src = pathlib.Path(program_path).read_text()
    if len(src.encode()) > MAX_SRC_BYTES:
        raise ValueError(f"program larger than {MAX_SRC_BYTES} bytes")
    m = FORBIDDEN.search(src)
    if m:
        raise ValueError(f"forbidden construct: {m.group(0)!r}")
    out = subprocess.run([sys.executable, "-I", "-c", _RUNNER, str(pathlib.Path(program_path).resolve())], capture_output=True, text=True,
                         timeout=timeout, cwd="/tmp")
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip().splitlines()[-1][:200] if out.stderr.strip() else "design() failed")
    return json.loads(out.stdout.strip().splitlines()[-1])


# ---------------------------------------------------------------- validation and build

def validate(d: dict, E: dict | None = None) -> dict:
    """Check types, ranges and envelope; return a normalised design. Raises ValueError on any violation."""
    E = E or envelope()
    out = _validate_one(d, E)
    from model import fabric
    kind = d.get("fabric", "switch")
    if kind not in fabric.OPTIONS:
        raise ValueError(f"fabric must be one of {fabric.OPTIONS}")
    if kind != "switch":
        out["fabric"] = kind
    if d.get("second_memory") is not None:
        s2 = d["second_memory"]
        if not isinstance(s2, dict):
            raise ValueError("second_memory must be a dict")
        if s2.get("memory") not in MEM:
            raise ValueError(f"second_memory.memory must be one of {sorted(MEM)} (a commodity memory)")
        if s2["memory"] == out["memory"]:
            raise ValueError("second_memory must be a different memory type from memory")
        if s2["memory"] in IN_PACKAGE or out["memory"] in IN_PACKAGE:
            raise ValueError("in-package memory (HBM, GDDR7 behind chiplets) cannot be combined with a second memory")
        m2 = _validate_one(s2, E, second=True)
        u2 = s2.get("units_per_chip")
        if not isinstance(u2, (int, float)) or int(u2) != u2 or u2 < 1:
            raise ValueError("second_memory.units_per_chip must be an integer >= 1")
        m2["units_per_chip"] = int(u2)
        pl = d.get("placement", "kv")
        if pl not in ("kv", "latent"):
            raise ValueError('placement must be "kv" or "latent"')
        out["second_memory"], out["placement"] = m2, pl
    elif "placement" in d:
        raise ValueError("placement needs a second_memory")
    return out


def _validate_one(d: dict, E: dict, second: bool = False) -> dict:
    mem = d.get("memory")
    if mem == "custom_dram" and not second:
        from search.device import validate_device
        from search.device import memory_entry
        out = dict(memory=mem, device=validate_device(d["device"], E), capacity_gb_per_unit=None, pin_rate_gbps=None)
        memory_entry(out["device"], E)                   # raises if the DRAM die cannot fit its own link
        out["capacity_gb_per_unit"] = out["device"]["die_capacity_gbit"] / 8
        out = _validate_common(d, out)
        sp = d.get("logic_split", "1x1")
        from search.device import SPLITS
        if sp not in SPLITS:
            raise ValueError(f"logic_split must be one of {sorted(SPLITS)}")
        if sp != "1x1":                                  # v5.1 (EXP30): chiplets on the organic package only
            if out["device"]["package"] != "standard":
                raise ValueError("logic_split applies to the standard (organic) package only")
            out["logic_split"] = sp
        return out
    if mem not in MEM:
        raise ValueError(f"memory must be one of {sorted(MEM) + ['custom_dram']}")
    spec = MEM[mem]
    rate = float(d["pin_rate_gbps"])
    env = E[spec["rate"]]
    lo, hi = env["low"] * spec.get("rate_scale", 1), env["high"] * spec.get("rate_scale", 1)
    if not (lo - 1e-9 <= rate <= hi + 1e-9):
        raise ValueError(f"pin_rate_gbps {rate} outside the envelope [{lo}, {hi}] ({spec['rate']})")
    cap = float(d["capacity_gb_per_unit"])
    if cap not in spec["caps"]:
        raise ValueError(f"capacity_gb_per_unit must be one of {spec['caps']} for {mem}")
    # v4.2 (review finding 3): pin rate is coupled to the package build. SOCAMM2 modules run 9.6 GT/s
    # (socamm2_module_footprint note; JESD328); GDDR7 in clamshell (6 GB per x32 position) ships at 28 Gb/s (RTX PRO
    # 6000, gddr7_pin_rate note); 16 GB per x16 LPDDR5X needs a tall stack, which ships at the server grade 9.6, not the
    # phone grade 10.7 [estimate].
    rmax = RATE_CAP.get((mem, cap), RATE_CAP.get((mem, None)))
    if rmax is not None and rate > rmax + 1e-9:
        raise ValueError(f"pin_rate_gbps {rate} above {rmax} for {mem} at {cap:g} GB per unit (package build limit)")
    out = dict(memory=mem, pin_rate_gbps=rate, capacity_gb_per_unit=cap)
    if mem in IN_PACKAGE and not second and "logic_dies" in d:      # v5.6: one or two logic dies (as B200/B300)
        if d["logic_dies"] not in (1, 2):
            raise ValueError("logic_dies must be 1 or 2")
        if d["logic_dies"] == 2:
            out["logic_dies"] = 2
    elif "logic_dies" in d:
        raise ValueError("logic_dies applies to in-package memory only")
    return out if second else _validate_common(d, out)


def _validate_common(d: dict, out: dict) -> dict:
    for k in ("units_per_chip", "serdes_lanes", "chips"):
        v = d[k]
        if int(v) != v:
            raise ValueError(f"{k} must be an integer")
        out[k] = int(v)
    out["flop_per_byte"] = float(d["flop_per_byte"])
    for k, (a, b) in LIMITS.items():
        if not (a <= out[k] <= b):
            raise ValueError(f"{k} = {out[k]} outside [{a}, {b}]")
    if out["units_per_chip"] < 1:
        raise ValueError("units_per_chip must be >= 1")
    return out


PRICE_KEYS = re.compile(r"usd|oem_margin|defect_per_cm2")


def _set_prices(node, scen: str, price_scen: str):
    """Replace every cost-only input (prices, margin, yield) at `scen` by its `price_scen` value, in place. Technology
    inputs (energy, areas, rates) stay at `scen`. EXP05 found that the old "high prices" check also moved energy."""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, dict) and "mid" in v and PRICE_KEYS.search(str(k)):
                v[scen] = v[price_scen]
            else:
                _set_prices(v, scen, price_scen)


def _set_energy(node, scen: str, energy_scen: str):
    """Replace every energy input at `scen` by its `energy_scen` value, in place (power-provisioning rule)."""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, dict) and "mid" in v and ENERGY_KEYS.search(str(k)):
                v[scen] = v[energy_scen]
            else:
                _set_energy(v, scen, energy_scen)


def _reserved_edge(d: dict, I: dict, scen: str) -> float:
    """Logic-die edge (mm) that a ring-0 custom DRAM die cannot face: SerDes lanes and a second memory's PHYs (v4.2)."""
    lanes = d["serdes_lanes"] if d["chips"] > 1 else 0
    e = lanes * I["fabric"]["serdes_shoreline_mm"][scen]
    if d.get("second_memory"):
        s2 = d["second_memory"]
        e += s2["units_per_chip"] * I["memory"][s2["memory"]]["shoreline_mm"][scen]
    return e


def _die_cost_per_wafer_usd(area: float, d0: float) -> float:
    """Wafers per good die (model/chassis.py: gross dies per 300 mm wafer, Poisson yield)."""
    r = 150.0
    dpw = math.pi * r * r / area - math.pi * 2 * r / math.sqrt(2 * area)
    return 1.0 / (dpw * math.exp(-area / 100 * d0))


def _chiplet_cost_ratio(area: float, k: int, f: float, d0: float) -> float:
    """v5.1 (EXP30): cost of k chiplets of area(1+f)/k over one die of `area`, same wafer price and defect density."""
    return k * _die_cost_per_wafer_usd(area * (1 + f) / k, d0) / _die_cost_per_wafer_usd(area, d0)


SUBSTRATE_PREMIUM_SCALE = 1.0     # R3 (v5.3): reporting band only (0.5 / 2.0); never changed inside a search


def build_design(d: dict, scen: str = "mid", price_shock: float = 1.0, price_scen: str | None = None,
                 energy_scen: str | None = None, uncapped: bool = False):
    """Build with v3 inputs, the candidate's pin rate and (held-out) a DRAM price multiplier or a price-only scenario.
    energy_scen moves only the energy inputs; uncapped lifts the power cap (to measure power). None if infeasible."""
    import model.chassis as Ch
    I = copy.deepcopy(Ch.load_inputs(3))
    I["fabric"]["switch_tray_rule"] = SWITCH_TRAY_RULE
    if d["memory"] == "custom_dram":
        from search.device import memory_entry
        x = memory_entry(d["device"], envelope())
        I["memory"]["custom_dram"] = x["memory"]
        u = d["units_per_chip"]
        S = I["silicon"]
        from search.device import SPLITS, SPLIT_ASSEMBLY, D2D_AREA_FRAC, split_perimeter_ratio, \
            d2d_pj_per_memory_bit, v53, SPLIT_TEST_USD
        split = d.get("logic_split", "1x1")
        k = SPLITS[split][0]
        S["usable_perimeter_floorplan"] = S["usable_perimeter"]
        S["package_usd"] = {s: S["package_usd"][s] * (1 + SPLIT_ASSEMBLY * (k - 1)) + x["pkg_usd_fixed"][s]
                            + u * x["attach_usd"][s] for s in ("low", "mid", "high")}
        M = I["memory"]["custom_dram"]
        if k > 1:       # v5.1 (EXP30): chiplets; die limit per chiplet, external edge, die-to-die energy
            f = D2D_AREA_FRAC[scen]
            S["max_die_mm2"] = S["max_die_mm2"] * k / (1 + f)
            S["usable_perimeter"] = S["usable_perimeter"] * split_perimeter_ratio(split) * math.sqrt(1 + f)
            M["io_pj_per_bit"] = {s: v + d2d_pj_per_memory_bit(s) if s in ("low", "mid", "high") else v
                                  for s, v in M["io_pj_per_bit"].items()}
            if v53():   # R5: known-good-die test of each chiplet
                S["package_usd"] = {s: v + SPLIT_TEST_USD * k for s, v in S["package_usd"].items()}
        # v4.2 (review finding 4): a failed die attach scraps the package, so logic die, package and in-package DRAM
        # are paid for 1 / y^dies times (search/device.py ATTACH_YIELD).
        from search.device import ATTACH_YIELD
        n_attach = u + (k if (k > 1 and v53()) else 0)          # R5 (v5.3): the logic chiplets are attached too
        for s in ("low", "mid", "high"):
            f = ATTACH_YIELD[s] ** -n_attach
            S["package_usd"][s] *= f
            S["wafer_usd"][s] *= f
            M["usd_per_gb"][s] *= f
    else:
        M = I["memory"][d["memory"]]
        M["unit_gbs"] = MEM[d["memory"]]["bits"] * d["pin_rate_gbps"] / 8
        if M.get("package") and d.get("logic_dies", 1) == 2:     # v5.6: two logic dies, each within the reticle
            from search.device import D2D_AREA_FRAC, split_perimeter_ratio, d2d_pj_per_memory_bit
            S, f = I["silicon"], D2D_AREA_FRAC[scen]
            S["max_die_mm2"] = S["max_die_mm2"] * 2 / (1 + f)
            S["usable_perimeter"] = S["usable_perimeter"] * split_perimeter_ratio("1x2") * math.sqrt(1 + f)
            M["io_pj_per_bit"] = {s: v + d2d_pj_per_memory_bit(s) if s in ("low", "mid", "high") else v
                                  for s, v in M["io_pj_per_bit"].items()}
    mem2 = None
    if d.get("second_memory"):
        s2 = d["second_memory"]
        M2 = I["memory"][s2["memory"]]
        M2["unit_gbs"] = MEM[s2["memory"]]["bits"] * s2["pin_rate_gbps"] / 8
        mem2 = (s2["memory"], s2["units_per_chip"], s2["capacity_gb_per_unit"], d.get("placement", "kv"))
        if price_shock != 1.0:
            M2["usd_per_gb"] = {k: (v * price_shock if k in ("low", "mid", "high") else v) for k, v in M2["usd_per_gb"].items()}
    if price_shock != 1.0:
        M["usd_per_gb"] = {k: (v * price_shock if k in ("low", "mid", "high") else v) for k, v in M["usd_per_gb"].items()}
    if price_scen and price_scen != scen:
        _set_prices(I, scen, price_scen)
    if energy_scen and energy_scen != scen:
        _set_energy(I, scen, energy_scen)
    if uncapped:
        I["envelope"]["power_w"] = 1e12
    lanes = d["serdes_lanes"]
    D = Ch.Design(d["memory"], d["units_per_chip"], d["capacity_gb_per_unit"], d["flop_per_byte"], lanes, d["chips"],
                  mem2=mem2, fabric=d.get("fabric", "switch"))
    b = Ch.build(D, scen, I)
    if b is not None and I["memory"][d["memory"]].get("package"):
        b = _in_package(b, D, d, I, scen, price_scen or scen)
    if b is not None and d["memory"] == "custom_dram":
        from search.device import floorplan, substrate_premium_usd, ATTACH_YIELD, SPLITS, D2D_AREA_FRAC
        split = d.get("logic_split", "1x1")
        k, f = SPLITS[split][0], (D2D_AREA_FRAC[scen] if split != "1x1" else 0.0)
        grow = 1.0
        args = (d["units_per_chip"], x["dram_die_mm2"][scen], d["device"]["package"], x["edge_mm"],
                _reserved_edge(d, I, scen))
        usable_fp = I["silicon"]["usable_perimeter_floorplan"]
        if k > 1:       # v5.1 (EXP30): k chiplets of A(1+f)g/k each, own Poisson yield; scale the die cost to match
            S = I["silicon"]
            # EXP30 amendment (before the grid): chiplet area may grow by g = 1.00-1.30 in 2% steps, the smallest
            # that passes reach (EXP28: splits need 2-12% more area at 21.92 mm); the growth is paid for.
            for g in [1 + 0.02 * i for i in range(16)]:
                if b["die_mm2"] * (1 + f) * g / k > S["max_die_mm2"] * (1 + f) / k + 1e-9:
                    break                                   # chiplet over 800 mm2
                fp = floorplan(b["die_mm2"] * (1 + f) * g, *args, usable=usable_fp, split=split)
                if fp["ok"]:
                    grow = g
                    break
            r = _chiplet_cost_ratio(b["die_mm2"], k, (1 + f) * grow - 1, S["defect_per_cm2"][scen])
            S["wafer_usd"][scen] *= r
            b = Ch.build(D, scen, I)
            if b is None:
                return None, I
        fp = floorplan(b["die_mm2"] * (1 + f) * grow, *args, usable=usable_fp, split=split)
        pkg_mm2 = max(1.2 * (b["die_mm2"] * (1 + f) * grow + d["units_per_chip"] * x["dram_die_mm2"][scen]),
                      fp["area_mm2"] or 0.0)
        from search.device import package_limits, v53
        area_lim, side_lim = package_limits(d["device"]["package"], x["package_area_limit"])
        if not fp["ok"] or pkg_mm2 > area_lim or (side_lim and max(fp["outline_mm"]) > side_lim + 1e-9):
            return None, I
        prem = substrate_premium_usd(pkg_mm2, price_scen or scen) if d["device"]["package"] == "standard" else 0.0
        prem *= SUBSTRATE_PREMIUM_SCALE        # R3 reporting band (1.0 in scoring)
        if prem > 0:                     # v5 (C6): large organic substrate, paid through the attach-yield factor
            n_att = d["units_per_chip"] + (k if (k > 1 and v53()) else 0)
            I["silicon"]["package_usd"][scen] += prem * ATTACH_YIELD[scen] ** -n_att
            b = Ch.build(D, scen, I)
            if b is None:
                return None, I
        b["package_mm2"], b["floorplan"], b["substrate_premium_usd"] = pkg_mm2, fp, prem   # v4.1/v5 ring placement
        if k > 1:
            b["chiplet_cost_ratio"], b["chiplet_area_growth"] = r, grow
    return b, I


def _in_package(b0: dict, D, d: dict, I: dict, scen: str, ps: str):
    """v5.6 (EXP43): rules for memory behind an interposer or fan-out package. Package area = 1.2 x (logic silicon +
    memory or chiplet footprint) within the interposer limit; the package is priced by that area on top of the organic
    substrate; each attach can fail and scrap the logic die, the package and (HBM) the stacks; in-package memory carries
    the chip seller's margin; two logic dies pay die-to-die area and their own yields. Returns the rebuilt design."""
    import model.chassis as Ch
    from search.device import D2D_AREA_FRAC, SPLIT_ASSEMBLY, SPLIT_TEST_USD, split_perimeter_ratio
    M, S = I["memory"][d["memory"]], I["silicon"]
    pk, u, k = M["package"], d["units_per_chip"], d.get("logic_dies", 1)
    f = D2D_AREA_FRAC[scen] if k > 1 else 0.0
    logic_mm2 = b0["die_mm2"] * (1 + f)
    pkg_mm2 = 1.2 * (logic_mm2 + u * pk["footprint_mm2_per_unit"])
    if pkg_mm2 > pk["area_limit_mm2"]:
        return None
    # Stacks sit against the logic silicon (review 2026-12-11): one footprint side of its perimeter each.
    perimeter = 4 * math.sqrt(logic_mm2) * (split_perimeter_ratio("1x2") if k > 1 else 1.0)
    if u * pk.get("adjacent_mm_per_unit", 0.0) > perimeter:
        return None
    if JOINT_PERIMETER and pk.get("adjacent_mm_per_unit"):
        lanes = d["serdes_lanes"] if d["chips"] > 1 else 0
        need = u * pk["adjacent_mm_per_unit"] + lanes * Ch._pick(I["fabric"]["serdes_shoreline_mm"], scen)
        if need > perimeter * S["usable_perimeter"]:
            return None
    attaches = math.ceil(u * pk["attaches_per_unit"]) + k
    y = pk["attach_yield"][ps] ** attaches
    S["package_usd"][scen] = (S["package_usd"][scen] * (1 + SPLIT_ASSEMBLY * (k - 1)) + pkg_mm2 * pk["usd_per_mm2"][scen]
                              + u * pk["unit_usd"][scen] + (SPLIT_TEST_USD * k if k > 1 else 0.0)) / y
    r = _chiplet_cost_ratio(b0["die_mm2"], k, f, S["defect_per_cm2"][scen]) if k > 1 else 1.0
    S["wafer_usd"][scen] *= r / y
    mm = (1 / y if pk["scraps_memory"] else 1.0)
    if pk["memory_margin"] and MEMORY_MARGIN:
        mm /= 1 - S["silicon_margin"][scen]
    M["usd_per_gb"] = {s: (v * mm if s == scen else v) for s, v in M["usd_per_gb"].items()}
    b = Ch.build(D, scen, I)
    if b is not None:
        b["package_mm2"], b["package_yield"], b["logic_dies"] = pkg_mm2, y, k
    return b


# ---------------------------------------------------------------- GPU reference (cached)

def gpu_reference(model: str, prec: str, u: int, scen: str = "mid", isl: int = ISL) -> dict:
    """HGX B300 tokens/s per server and price at u tok/s per user (GPU-favourable rule of EXP03). For a context other
    than 8k there is no measured run: model-only, raised by DeepSeek-R1's measured / model factor at 8k (EXP08)."""
    key = f"{model}|{prec}|{u}|{scen}" + ("" if isl == ISL else f"|{isl}")
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    if key in cache:
        return cache[key]
    import calibrate_gpu as C
    import run_exp03 as R
    from run_exp02 import GPU_PRICE
    C.set_lengths("measured")          # EXP06 data correction: mean lengths, whole-request Little's law
    R.measured_frontier.__dict__.pop("pts", None)
    from model.gpu_baseline import fitted_params, best_at_target
    if isl != ISL:
        m = best_at_target("b300", model, prec, isl + OSL / 2, isl + OSL, 1 / u, fitted_params(), mtp=True)
        f = R.gpu_side("deepseek_v3", "fp4", u, fitted_params())["model_correction"]
        res = dict(tok_s=(8 * m["tok_s_gpu"] if m else 0.0) * f, price_usd=GPU_PRICE[scen], measured=False)
        cache[key] = res
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(cache, indent=1))
        return res
    g = R.gpu_side(model, prec, u, fitted_params())
    tok = g["gpu_tok_s"]
    if g["gpu_measured_tok_s"] <= 0:          # model-only: raise by DeepSeek's measured / model factor at this speed
        ds = R.gpu_side("deepseek_v3", "fp4", u, fitted_params())
        f = ds["model_correction"]
        if model == "qwen35_397b":            # Qwen3.5 uses its own, larger GB300 factor (EXP03, Plan 3.2)
            from exp03_analyze import qwen_factors
            f = max(f, qwen_factors().get(u, 1.0))
        tok = max(tok, g["gpu_model_tok_s"] * f)
    res = dict(tok_s=tok, price_usd=GPU_PRICE[scen], measured=g["gpu_measured_tok_s"] > 0)
    cache[key] = res
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=1))
    return res


# ---------------------------------------------------------------- scoring

def _ratio(b: dict, model: str, prec: str, u: int, P, scen: str, isl: int = ISL, *, single_stage: bool = False,
           energy_w: float | None = None) -> tuple[float, dict | None]:
    from model.chassis import evaluate as ev_layout
    from model.gpu_baseline import drafts_for
    alpha = SPEC_ALPHA.get(model) if SPEC_ALPHA else None
    if alpha is not None:                     # v5.8 objective: drafts on both sides at this acceptance
        from dataclasses import replace
        P = replace(P, mtp_alpha=alpha)
    drafts = SPEC_DRAFTS if alpha is not None else drafts_for(model, True)
    ev = ev_layout(b, model, prec, isl, OSL, 1 / u, P, drafts=drafts, single_stage=single_stage)
    if not ev:
        return 0.0, None
    g = spec_reference(model, prec, u, scen, isl, alpha) if alpha is not None else gpu_reference(model, prec, u, scen, isl)
    w = b["power_w"] if energy_w is None else energy_w
    ch = ev["tok_s"] / (b["price_usd"] + w / 1e3 * PER_KW_4YR)
    gp = g["tok_s"] / (g["price_usd"] + GPU_KW * PER_KW_4YR)
    return ch / gp, ev


def _why_infeasible(d: dict, I: dict, scen: str) -> str:
    """Name the hard limit a design breaks, so the proposer gets a useful error message."""
    import model.chassis as Ch
    J = copy.deepcopy(I)
    J["envelope"]["power_w"], J["envelope"]["rack_units"], J["silicon"]["max_die_mm2"] = 1e12, 1e9, 1e9
    if d["memory"] == "custom_dram":
        from search.device import memory_entry
        x = memory_entry(d["device"], envelope())
        if d["units_per_chip"] > x["memory"]["max_units_per_chip"]:
            return "units_per_chip above 64"
    elif d["units_per_chip"] > I["memory"][d["memory"]]["max_units_per_chip"]:
        return f"units_per_chip above {I['memory'][d['memory']]['max_units_per_chip']} for {d['memory']}"
    mem2 = None
    if d.get("second_memory"):
        s2 = d["second_memory"]
        lim2 = I["memory"][s2["memory"]]["max_units_per_chip"]
        if s2["units_per_chip"] > lim2:
            return f"second_memory.units_per_chip above {lim2} for {s2['memory']}"
        mem2 = (s2["memory"], s2["units_per_chip"], s2["capacity_gb_per_unit"], d.get("placement", "kv"))
    b = Ch.build(Ch.Design(d["memory"], d["units_per_chip"], d["capacity_gb_per_unit"], d["flop_per_byte"],
                           d["serdes_lanes"], d["chips"], mem2=mem2, fabric=d.get("fabric", "switch")), scen, J)
    if b is None:
        return "direct fabric cannot meet chip count, endpoint lanes or copper reach"
    why = []
    if d["memory"] == "custom_dram":
        from search.device import floorplan, SPLITS, D2D_AREA_FRAC
        split = d.get("logic_split", "1x1")
        f = D2D_AREA_FRAC[scen] if split != "1x1" else 0.0
        from search.device import package_limits
        kk = SPLITS[split][0]
        usable_fp = I["silicon"].get("usable_perimeter_floorplan", I["silicon"]["usable_perimeter"])
        grows = [1 + 0.02 * i for i in range(16)] if kk > 1 else [1.0]   # R7: the paid growth build_design allows
        for g in grows:
            fp = floorplan(b["die_mm2"] * (1 + f) * g, d["units_per_chip"], x["dram_die_mm2"][scen],
                           d["device"]["package"], x["edge_mm"], _reserved_edge(d, I, scen), usable=usable_fp,
                           split=split)
            if fp["ok"]:
                break
        if not fp["ok"]:
            why.append(fp["why"] + (" even with 30% chiplet growth" if kk > 1 else ""))
        pkg_mm2 = max(1.2 * (b["die_mm2"] * (1 + f) * g + d["units_per_chip"] * x["dram_die_mm2"][scen]),
                      fp["area_mm2"] or 0.0)
        area_lim, side_lim = package_limits(d["device"]["package"], x["package_area_limit"])
        if pkg_mm2 > area_lim:
            why.append(f"package area {pkg_mm2:.0f} mm2 > {area_lim} mm2 ({d['device']['package']})")
        if side_lim and fp["ok"] and max(fp["outline_mm"]) > side_lim:
            why.append(f"package side {max(fp['outline_mm']):.1f} mm > {side_lim:.0f} mm (2026 organic substrate)")
    if b["die_mm2"] > I["silicon"]["max_die_mm2"]:
        why.append(f"die {b['die_mm2']:.0f} mm2 > {I['silicon']['max_die_mm2']} mm2")
    pk = I["memory"].get(d["memory"], {}).get("package") if d["memory"] != "custom_dram" else None
    if pk:
        pkg = 1.2 * (b["die_mm2"] + d["units_per_chip"] * pk["footprint_mm2_per_unit"])
        if pkg > pk["area_limit_mm2"]:
            why.append(f"package area {pkg:.0f} mm2 > {pk['area_limit_mm2']} mm2 (interposer limit)")
        if d["units_per_chip"] * pk.get("adjacent_mm_per_unit", 0.0) > 4 * math.sqrt(b["die_mm2"]):
            why.append("the stacks need more logic-die perimeter than the die has (11 mm each)")
    if b["power_w"] > I["envelope"]["power_w"]:
        why.append(f"power {b['power_w'] / 1e3:.1f} kW > {I['envelope']['power_w'] / 1e3:.0f} kW")
    lim = I["envelope"]["rack_units"] * Ch._pick(I["envelope"]["board_m2_per_u"], scen)
    if b["board_m2"] > lim:
        why.append(f"board area {b['board_m2']:.2f} m2 > {lim:.2f} m2")
    return "; ".join(why) or "unknown"


def provisioned_power_w(d: dict, price_shock: float = 1.0, per_chip: bool = False):
    """Power at full load with every energy input at its unfavourable value and the rest at mid (no power cap).
    per_chip=True returns (box W, chip package W)."""
    b, _ = build_design(d, "mid", price_shock, None, energy_scen="high", uncapped=True)
    if per_chip:
        return (b["power_w"], b["chip_w"]) if b is not None else (float("inf"), float("inf"))
    return b["power_w"] if b is not None else float("inf")


def score(d: dict, cases=SEARCH, scen: str = "mid", price_shock: float = 1.0, price_scen: str | None = None,
          eta_attn: float | None = None, provisioning: bool = True, *, single_stage: bool = False,
          fabric_hop_us: float | None = None, include_layouts: bool = False) -> dict:
    from dataclasses import replace
    from model.chassis import chassis_params
    b, I = build_design(d, scen, price_shock, price_scen)
    if b is None:
        return dict(combined_score=0.0, error=f"infeasible: {_why_infeasible(d, I, scen)}", capacity_bin=0.0, cost_bw_bin=0.0)
    if fabric_hop_us is not None and b["device"].get("fabric"):
        b["device"]["fabric"] = replace(b["device"]["fabric"], hop_s=fabric_hop_us * 1e-6)
    p_prov, chip_prov = provisioned_power_w(d, price_shock, per_chip=True)
    if provisioning and chip_prov > COOLED_DEVICE_W:
        return dict(combined_score=0.0, error=(f"infeasible: one chip package draws {chip_prov:.0f} W with unfavourable "
                                               f"energy inputs > {COOLED_DEVICE_W:.0f} W, the most a shipping cooled device "
                                               f"takes (cooled_device_power; use more, smaller chips)"),
                    capacity_bin=0.0, cost_bw_bin=0.0)
    if provisioning and p_prov > I["envelope"]["power_w"]:
        return dict(combined_score=0.0, error=(f"infeasible: power {p_prov / 1e3:.1f} kW with unfavourable energy inputs "
                                               f"> {I['envelope']['power_w'] / 1e3:.0f} kW (provisioning rule; "
                                               f"{b['power_w'] / 1e3:.1f} kW at mid inputs)"),
                    power_kw=round(b["power_w"] / 1e3, 2), power_kw_provisioned=round(p_prov / 1e3, 2),
                    capacity_bin=0.0, cost_bw_bin=0.0)
    _, tau, cf, em = SETTING
    P = chassis_params(scen, tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    if eta_attn is not None:
        P = replace(P, eta_attn=eta_attn)
    per, logs, layouts = {}, [], {}
    energy_w = p_prov if ENERGY_ON_PROVISIONED and math.isfinite(p_prov) else None
    for c in cases:
        model, prec, u, isl = _case(c)
        Pc = serving_params(P) if isl <= TERM_MAX_ISL else P
        r, ev = _ratio(b, model, prec, u, Pc, price_scen or scen, isl, single_stage=single_stage, energy_w=energy_w)
        key = _case_key(model, u, isl)
        per[key] = round(r, 4)
        layouts[key] = ev
        logs.append(math.log(max(r, 1e-6)))
    gm = math.exp(sum(logs) / len(logs)) if all(v > 0 for v in per.values()) else 0.0
    cap_tb = b["mem_gb_total"] / 1e3
    usd_per_gbs = b["price_usd"] / (b["bw_total_tbs"] * 1e3)
    # Still feasible (power, area) under the unfavourable technology inputs? Reported, not scored: EXP05's winners sat
    # at 98 % of the power cap and all failed it.
    b_hi, _ = build_design(d, "high", price_shock, "mid") if scen != "high" else (b, I)
    return dict(combined_score=round(gm, 4), **{f"ratio_{k}": v for k, v in per.items()},
                **({"layouts": layouts} if include_layouts else {}),
                feasible_unfavourable=b_hi is not None,
                capacity_tb=round(cap_tb, 3), bandwidth_tbs=round(b["bw_total_tbs"], 2), price_usd=round(b["price_usd"]),
                power_kw=round(b["power_w"] / 1e3, 2), power_kw_provisioned=round(p_prov / 1e3, 2),
                die_mm2=round(b["die_mm2"], 1), usd_per_gbs=round(usd_per_gbs, 2),
                # MAP-Elites features in [0, 1]: capacity 0.1-10 TB and $/(GB/s) 0.3-30, both on log scales
                capacity_bin=min(1.0, max(0.0, (math.log10(cap_tb) + 1) / 2)),
                cost_bw_bin=min(1.0, max(0.0, (math.log10(usd_per_gbs) + 0.5) / 2)),
                # EXP69 niches (v5.8): memory family (so one family cannot evict another, as HBM3E was in EXP44) and
                # EXP68's two levers, capacity per unit bandwidth (3-300 GB per TB/s) and compute per byte (50-800), log
                family_bin=(FAMILIES.index(d["memory"]) + 0.5) / len(FAMILIES),
                cap_per_bw_bin=min(1.0, max(0.0, math.log10(b["mem_gb_total"] / b["bw_total_tbs"] / 3) / 2)),
                flop_per_byte_bin=min(1.0, max(0.0, math.log10(d["flop_per_byte"] / 50) / math.log10(16))))


def evaluate(program_path: str) -> dict:
    """OpenEvolve entry point."""
    try:
        raw = load_design(program_path)
        limits = envelope()
        d = validate(raw, limits)
        dev = d.get("device")
        if (dev and dev["package"] == "standard" and "column_organization" not in dev
                and dev["bandwidth_per_die_gbs"] > limits["custom_dram_column_class_GBps"]["low"]):
            raise ValueError("Organic-package custom DRAM above 120 GB/s requires a priced column_organization")
    except Exception as e:  # noqa: BLE001 - every failure scores 0
        return dict(combined_score=0.0, error=f"{type(e).__name__}: {e}"[:300], capacity_bin=0.0, cost_bw_bin=0.0)
    try:
        return score(d)
    except Exception as e:  # noqa: BLE001
        return dict(combined_score=0.0, error=f"evaluation failed: {type(e).__name__}: {e}"[:300],
                    capacity_bin=0.0, cost_bw_bin=0.0)


def heldout(d: dict) -> dict:
    """S3 re-scoring: held-out workloads and speeds, plus the low and high price vectors and a +50 % DRAM price shock
    on the search workloads. Never called by the search."""
    d = validate(d)
    out = dict(heldout_workloads=score(d, HELDOUT), prices_low=score(d, SEARCH, "mid", price_scen="low"),
               prices_high=score(d, SEARCH, "mid", price_scen="high"), dram_shock_1p5=score(d, SEARCH, "mid", 1.5),
               dram_pre2025=score(d, SEARCH, "mid", PRE2025_DRAM_SHOCK))
    for e in LAUNCH_DAY_ETA_ATTN:
        out[f"launch_day_attention_{e:.3f}"] = score(d, SEARCH, eta_attn=e)
    out["all_favourable"] = score(d, SEARCH, "low", provisioning=False)
    out["all_unfavourable"] = score(d, SEARCH, "high", provisioning=False)
    return out


import os as _os
if _os.environ.get("DC_OBJECTIVE") == "spec69":
    enable_spec()

if __name__ == "__main__":
    print(json.dumps(evaluate(sys.argv[1]), indent=1))
