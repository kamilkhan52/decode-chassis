#!/usr/bin/env python3
"""EXP26: can unedited LLMCompass area functions anchor H100 and B300 compute-die area?

Preregistration: experiments/EXP26_llmcompass_compute_anchor.md (c5543c0). Runs the pinned upstream
area functions from outside their checkout, with no fit. Writes results/EXP26/analysis.json.
Rerun: python3 -B tools/exp26_llmcompass_area.py
"""
import copy
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LC = os.path.join(REPO, "ext", "LLMCompass")
sys.path.insert(0, LC)
import cost_model.cost_model as cm  # noqa: E402  (upstream, unedited)

PIN = "2e015fd2ee750e6cad8d7152df52551e5b41ef20"
SUB_PIN = "d98ac0586faaf63f8f4eac94aa7cd50f37421c1f"
GATE = 0.20


def core(name, sms, sa_w, sa_h, int32, fp32, fp64, sram_kb, node):
    return {
        "name": name,
        "device": {
            "compute_chiplet": {
                "physical_core_count": sms,
                "process_node": node,
                "core": {
                    "sublane_count": 4,
                    "systolic_array": {"array_width": sa_w, "array_height": sa_h, "data_type": "fp16"},
                    "vector_unit": {"vector_width": 32, "int32_count": int32, "fp16_count": 0,
                                    "fp32_count": fp32, "fp64_count": fp64},
                    "register_file": {"num_reg_files": 1, "num_registers": 16384,
                                      "register_bitwidth": 32, "num_rdwr_ports": 4},
                    "SRAM_KB": sram_kb,
                },
            },
            "memory_protocol": "HBM2e",
            "io": {"process_node": node},
        },
        "interconnect": {"link": {"name": "NVLink4"}},
    }


def h100(node="5nm"):
    c = core("NVIDIA GH100", 144, 16, 32, 16, 32, 16, 256, node)
    c["device"]["io"].update(physical_global_buffer_MB=60, memory_channel_physical_count=6)
    c["interconnect"]["link_count_per_device"] = 18
    return {"cfg": c, "pcie_lanes": 16, "tmem_kb_per_sm": 0, "dies": 1}


def b300_die(node="5nm", sa=(32, 32)):
    c = core("NVIDIA B300 die", 80, sa[0], sa[1], 32, 32, 1, 256, node)
    c["device"]["io"].update(physical_global_buffer_MB=63, memory_channel_physical_count=4)
    c["interconnect"]["link_count_per_device"] = 9
    return {"cfg": c, "pcie_lanes": 8, "tmem_kb_per_sm": 256, "dies": 2}


def evaluate(spec, io_mult=1.0):
    cfg = spec["cfg"]
    node = cfg["device"]["compute_chiplet"]["process_node"]
    td, sram = cm.find_logic_sram_transistor_density(node)
    _, core_map, comp = cm.calc_compute_chiplet_area_mm2(cfg, verbose=True)
    _, io = cm.calc_io_die_area_mm2(cfg, verbose=True)
    pcie_phy = cm.calc_mem_phy_area_mm2(cm.PCIE5, spec["pcie_lanes"])
    pcie_ctrl = cm.calc_mem_controller_area_mm2(cm.PCIE5, spec["pcie_lanes"], td)
    sms = cfg["device"]["compute_chiplet"]["physical_core_count"]
    tmem = sms * cm.calc_cache_sram_area_mm2(spec["tmem_kb_per_sm"] * 1024, sram) if spec["tmem_kb_per_sm"] else 0.0
    off = (io["mem_phy_area"] + io["mem_controller_area"] + io["device_phy_area"]
           + io["device_controller_area"] + pcie_phy + pcie_ctrl)
    per_die = {
        "cores": comp["cores_area"],
        "tensor_arrays": core_map["sa_area"] * sms,
        "core_local_sram": core_map["local_buffer_area"] * sms,
        "tensor_memory_sram": tmem,
        "on_chip_crossbar": comp["crossbar_area"],
        "l2_global_buffer": io["global_buffer_area"],
        "hbm_phy": io["mem_phy_area"] * io_mult,
        "hbm_controller": io["mem_controller_area"] * io_mult,
        "nvlink_phy": io["device_phy_area"] * io_mult,
        "nvlink_controller": io["device_controller_area"] * io_mult,
        "pcie_phy": pcie_phy * io_mult,
        "pcie_controller": pcie_ctrl * io_mult,
    }
    total_die = (comp["cores_area"] + tmem + comp["crossbar_area"] + io["global_buffer_area"] + off * io_mult)
    d = spec["dies"]
    return {"per_die_mm2": per_die, "per_die_total_mm2": total_die, "dies": d,
            "package_silicon_mm2": total_die * d,
            "tensor_plus_local_sram_mm2": d * (per_die["tensor_arrays"] + per_die["core_local_sram"] + tmem)}


def ga100_control():
    with open(os.path.join(LC, "configs", "GA100.json")) as f:
        g = json.load(f)
    with open(os.path.join(LC, "configs", "mi210_template.json")) as f:
        m = json.load(f)
    out = {}
    for name, cfg in (("A100", g), ("MI210", m)):
        _, _, comp = cm.calc_compute_chiplet_area_mm2(cfg, verbose=True)
        _, io = cm.calc_io_die_area_mm2(cfg, verbose=True)
        sim = [comp["cores_area"], comp["crossbar_area"], io["global_buffer_area"], io["mem_phy_area"],
               io["mem_controller_area"], io["device_phy_area"], io["device_controller_area"], 0.0]
        out[name] = sim
    real = {"A100": [], "MI210": []}
    with open(os.path.join(LC, "ae", "figure6", "real_hardware", "die_area.csv")) as f:
        for line in f:
            a, b = [float(x) for x in line.replace("\t", "").split(",")]
            real["A100"].append(a)
            real["MI210"].append(b)
    res = {}
    for k in out:
        sim_t, real_t = sum(out[k]), sum(real[k])
        covered_real = sum(real[k][:7])  # exclude 'Other' (category 8)
        res[k] = {"sim_components_mm2": out[k], "real_components_mm2": real[k],
                  "sim_total_mm2": sim_t, "real_whole_outline_mm2": real_t,
                  "error_vs_whole_outline": sim_t / real_t - 1,
                  "real_covered_components_mm2": covered_real,
                  "error_vs_covered_components": sim_t / covered_real - 1}
    return res


def main():
    head = subprocess.run(["git", "-C", LC, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sub = subprocess.run(["git", "-C", os.path.join(LC, "cost_model", "supply_chain"), "rev-parse", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", LC, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    assert head == PIN and sub == SUB_PIN, (head, sub)

    targets = {"H100": {"measured_mm2": 814.0, "src": "NVIDIA Hopper whitepaper Table 3 (GH100 814 mm2)",
                        "dense_fp8_tflops": 1979.0, "cap_w": 700.0},
               "B300": {"measured_mm2": 1600.0, "src": "OCP thermal whitepaper PDF p.74, reported silicon area (2 dies)",
                        "dense_fp8_tflops": 4500.0, "cap_w": 1100.0}}
    cases = {
        "H100": {"central": (h100(), 1.0), "node_6nm": (h100("6nm"), 1.0),
                 "io_x0.75": (h100(), 0.75), "io_x1.25": (h100(), 1.25)},
        "B300": {"central": (b300_die(), 1.0), "node_6nm": (b300_die("6nm"), 1.0),
                 "io_x0.75": (b300_die(), 0.75), "io_x1.25": (b300_die(), 1.25),
                 "array_16x32": (b300_die(sa=(16, 32)), 1.0)},
    }
    results = {}
    for tgt, cs in cases.items():
        meas = targets[tgt]["measured_mm2"]
        results[tgt] = {}
        for cname, (spec, mult) in cs.items():
            r = evaluate(spec, mult)
            r["error"] = r["package_silicon_mm2"] / meas - 1
            r["within_gate"] = bool(abs(r["error"]) <= GATE)
            r["dense_fp8_tflops_per_mm2_whole_die"] = targets[tgt]["dense_fp8_tflops"] / r["package_silicon_mm2"]
            r["dense_fp8_tflops_per_mm2_tensor_plus_local_sram"] = (
                targets[tgt]["dense_fp8_tflops"] / r["tensor_plus_local_sram_mm2"])
            results[tgt][cname] = r
    all_pass = {t: all(v["within_gate"] for v in results[t].values()) for t in results}

    # B300 cap residual, the archived three subtractions held fixed (256 W HBM, 48 W HBM PHY, 72 W NVLink).
    cap = {f"{w:.0f}W": {"residual_w": w - 256 - 48 - 72, "w_per_dense_fp8_tflops": (w - 256 - 48 - 72) / 4500}
           for w in (1100.0, 1400.0)}
    measured_density = {t: targets[t]["dense_fp8_tflops"] / targets[t]["measured_mm2"] for t in targets}

    out = {
        "experiment": "EXP26", "prereg_commit": "c5543c0",
        "llmcompass_commit": head, "ttm_cas_commit": sub, "checkout_dirty": bool(dirty),
        "gate_abs_error": GATE, "targets": targets,
        "figure6_build_control": ga100_control(),
        "results": results,
        "area_admission": {"H100_all_cases_within_gate": all_pass["H100"],
                           "B300_all_cases_within_gate": all_pass["B300"],
                           "B300_is_diagnostic_only": True,
                           "admitted": False},
        "power": {"llmcompass_active_power_model": "absent at pinned commit (no power/energy code in hardware_model, "
                  "software_model or cost_model)", "admitted": False,
                  "b300_cap_residual_archived_subtractions": cap},
        "measured_whole_die_dense_fp8_tflops_per_mm2": measured_density,
        "carry_forward": {"fp8_tflops_per_mm2_tensor_plus_local_sram": [2.5, 5.3],
                          "fp8_w_per_tflops_compute_only": [0.18, 0.30]},
        "cpu_seconds_note": "well under one CPU-minute; zero GPU",
    }
    # Admission: B300 has proxy geometry (L2, FP64, NV-HBI, decompression absent) so it is diagnostic only;
    # a whole-die admission needs both targets within gate in every case AND known geometry, so it cannot be admitted.
    out["area_admission"]["reason"] = (
        "B300 uses proxy geometry (L2 from GB200 usable cache, FP64 lanes, unrepresented NV-HBI, special-function and "
        "decompression engines), so the preregistered rule cannot admit a whole-die estimate even if both errors pass.")
    os.makedirs(os.path.join(REPO, "results", "EXP26"), exist_ok=True)
    with open(os.path.join(REPO, "results", "EXP26", "analysis.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True, default=float)
    for tgt in results:
        for c, r in results[tgt].items():
            print(f"{tgt:5s} {c:12s} {r['package_silicon_mm2']:8.1f} mm2  err {r['error']*100:+6.1f}%  "
                  f"tensor+sram {r['tensor_plus_local_sram_mm2']:6.1f} -> {r['dense_fp8_tflops_per_mm2_tensor_plus_local_sram']:.2f} TF/mm2")
    for k, v in out["figure6_build_control"].items():
        print(k, f"sim {v['sim_total_mm2']:.1f} vs outline {v['real_whole_outline_mm2']:.1f} ({v['error_vs_whole_outline']*100:+.1f}%), "
              f"covered {v['real_covered_components_mm2']:.1f} ({v['error_vs_covered_components']*100:+.1f}%)")
    print("cap", cap, "dirty", bool(dirty))


if __name__ == "__main__":
    main()
