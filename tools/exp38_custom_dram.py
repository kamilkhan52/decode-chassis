#!/usr/bin/env python3
"""Re-score the preregistered fixed DRAM substitutions and archive each completed cell."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from search import device as D
from search import evaluator as E
from model.chassis import load_inputs
from tools.exp37_fabrics import write

OUT = ROOT / "results" / "EXP38"
SOURCE = ROOT / "results" / "EXP35" / "analysis.json"


def variants(custom):
    yield "custom_120_at_16", custom
    seed = custom["device"]

    def with_core(rate, bandwidth, organization=None, density=seed["bit_density_gbit_mm2"]):
        dev = dict(package="standard", link_rate_gts=rate, bandwidth_per_die_gbs=bandwidth,
                   die_capacity_gbit=seed["die_capacity_gbit"])
        if organization:
            dev["column_organization"] = organization
        else:
            dev["bit_density_gbit_mm2"] = density
        return E.validate(dict(custom, device=dev,
                               flop_per_byte=custom["flop_per_byte"] * seed["bandwidth_per_die_gbs"] / bandwidth))

    base = dict(bank_groups=16, column_bytes=32)
    yield "explicit_120_at_16", with_core(16, 120, base)
    yield "explicit_120_at_24", with_core(24, 120, base)
    for tag, org in (("more_groups", dict(base, bank_groups=24)), ("wider_path", dict(base, column_bytes=64))):
        for bandwidth in (120, 135, 150):
            yield f"{tag}_{bandwidth}_at_24", with_core(24, bandwidth, org)
    yield "legacy_hbm_150_at_24", with_core(24, 150, density=0.198)


def measure(design):
    built, inputs = E.build_design(design, uncapped=True)
    provisioned_w, chip_w = E.provisioned_power_w(design, per_chip=True)
    train = E.score(design, include_layouts=True)
    held = E.score(design, cases=E.HELDOUT)
    ret = dict(design=design, train=train, heldout=held, hardware=None)
    dev = design.get("device")
    if dev:
        entry = D.memory_entry(dev, E.envelope())
        ret["die"] = {k: entry[k] for k in ("dram_die_mm2", "link", "link_pj_scen")}
        ret["die"]["memory_pj_per_bit"] = entry["memory"]["io_pj_per_bit"]
        ret["die"]["memory_usd_per_gb_before_attach_yield"] = entry["memory"]["usd_per_gb"]
        if "column_organization" in dev:
            ret["die"]["core"] = D.column_organization(dev["column_organization"], E.envelope())
    if built is None:
        return ret
    h = dict(central_w=built["power_w"], provisioned_w=provisioned_w, provisioned_chip_w=chip_w,
             peak_tbps=built["bw_total_tbs"], installed_gb=built["mem_gb_total"],
             fp8_tflops_per_package=built["device"]["fp8"] / 1e12,
             purchase_usd=built["price_usd"], parts_usd=built["parts"],
             four_year_usd=built["price_usd"] + built["power_w"] / 1e3 * E.PER_KW_4YR)
    if dev:
        mem = inputs["memory"]["custom_dram"]
        # At provisioned power, the split surcharge is already included in the memory input.
        budget_w = load_inputs(3)["envelope"]["power_w"] - provisioned_w
        rate_tbitps = 8 * built["bw_total_tbs"]
        installed_energy = mem["io_pj_per_bit"]["high"]
        h.update(package_mm2=built["package_mm2"], floorplan=built["floorplan"],
                 total_memory_pj_per_bit_high=installed_energy,
                 power_margin_w=budget_w, max_memory_pj_per_bit=installed_energy + budget_w / rate_tbitps)
    ret["hardware"] = h
    if train["combined_score"] > 0:
        ret["pre2025"] = E.score(design, price_shock=E.PRE2025_DRAM_SHOCK)
    else:
        ret["train_without_provisioning"] = E.score(design, provisioning=False, include_layouts=True)
        ret["heldout_without_provisioning"] = E.score(design, cases=E.HELDOUT, provisioning=False)
    return ret


def conditional_power(rows):
    """Pay the same non-memory load even when a candidate cannot be placed."""
    ref = rows["custom_120_at_16"]
    surcharge = D.d2d_pj_per_memory_bit("high")
    ref_hardware = ref["hardware"]
    nonmemory_w = ref_hardware["provisioned_w"] - 8 * ref_hardware["peak_tbps"] * ref_hardware["total_memory_pj_per_bit_high"]
    limit_w = load_inputs(3)["envelope"]["power_w"]
    projected = {}
    for k, r in rows.items():
        if "die" not in r:
            continue
        design = r["design"]
        rate_tbps = design["device"]["bandwidth_per_die_gbs"] * design["units_per_chip"] * design["chips"] / 1e3
        energy = r["die"]["memory_pj_per_bit"]["high"] + surcharge
        watts = nonmemory_w + 8 * rate_tbps * energy
        if r["hardware"]:
            assert math.isclose(watts, r["hardware"]["provisioned_w"]), k
        projected[k] = dict(provisioned_w_if_placed=watts, margin_w=limit_w - watts,
                            total_memory_pj_per_bit=energy, max_memory_pj_per_bit=(limit_w - nonmemory_w) / (8 * rate_tbps))
    return projected


def placement_sensitivity(design):
    """Fixed area-only points at 120 GB/s/24 GT/s, which uses the same modules as 150 GB/s."""
    device = dict(design["device"])
    del device["column_organization"]
    rows = []
    for density in (0.25, 0.24, 0.23, 0.22, 0.198):
        candidate = E.validate(dict(design, device=dict(device, bit_density_gbit_mm2=density)))
        b, inputs = E.build_design(candidate, uncapped=True)
        die_area = D.memory_entry(candidate["device"], E.envelope())["dram_die_mm2"]["mid"]
        cell = dict(density_gbit_mm2=density, dram_die_mm2=die_area, passes_geometry=b is not None)
        if b:
            cell.update(package_mm2=b["package_mm2"], growth=b["chiplet_area_growth"],
                        longest_side_mm=max(b["floorplan"]["outline_mm"]),
                        worst_centreline_mm=b["floorplan"]["worst_centreline_mm"])
        else:
            cell["error"] = E._why_infeasible(candidate, inputs, "mid")
        rows.append(cell)
    return rows


def figure_data(rows, projected):
    fields = ("case", "die_GB_per_s", "die_area_mm2", "package_mm2", "central_W", "provisioned_W",
              "conditional_provisioned_W_if_placed", "search_score", "heldout_score", "four_year_USD", "passes_hard_gates")
    with (OUT / "figure_data.csv").open("w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(fields)
        for name, r in rows.items():
            h = r["hardware"] or {}
            design = r["design"]
            bandwidth = (design["device"]["bandwidth_per_die_gbs"] if "device" in design
                         else E.MEM[design["memory"]]["bits"] * design["pin_rate_gbps"] / 8)
            w.writerow((name, bandwidth,
                        r.get("die", {}).get("dram_die_mm2", {}).get("mid"), h.get("package_mm2"),
                        h.get("central_w"), h.get("provisioned_w"), projected.get(name, {}).get("provisioned_w_if_placed"),
                        r["train"]["combined_score"],
                        r["heldout"]["combined_score"], h.get("four_year_usd"), bool(h) and "error" not in r["train"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recompute", action="store_true")
    args = p.parse_args()
    path = OUT / "analysis.json"
    rows = json.loads(path.read_text()) if path.exists() and not args.recompute else {}
    refs = json.loads(SOURCE.read_text())["hook_best"]
    design_rows = [("gddr7_120", E.validate(refs["gddr7"]["design"])),
                   *variants(E.validate(refs["custom_dram"]["design"]))]
    for name, design in design_rows:
        if name in rows:
            if rows[name]["design"] != design:
                raise ValueError(f"{name}: stored design differs; use --recompute")
            continue
        ret = measure(design)
        rows[name] = ret
        write(path, rows)
        print(name, ret["train"]["combined_score"], ret["heldout"]["combined_score"],
              (ret["hardware"] or {}).get("provisioned_w"), ret["train"].get("error", ""), flush=True)
    for name, family in (("gddr7_120", "gddr7"), ("custom_120_at_16", "custom_dram")):
        assert rows[name]["train"]["combined_score"] == refs[family]["v54"]
    old, explicit = rows["custom_120_at_16"], rows["explicit_120_at_16"]
    for field in ("train", "heldout", "hardware", "pre2025"):
        assert old[field] == explicit[field], f"120 GB/s explicit reference changed {field}"
    for r in list(rows.values())[1:]:
        h = r["hardware"]
        if h:
            assert math.isclose(h["fp8_tflops_per_package"], old["hardware"]["fp8_tflops_per_package"])
            assert h["installed_gb"] == old["hardware"]["installed_gb"]
    projected = conditional_power(rows)
    write(OUT / "diagnostics.json", dict(conditional_power=projected,
                                         placement_sensitivity=placement_sensitivity(rows["explicit_120_at_24"]["design"])))
    figure_data(rows, projected)


if __name__ == "__main__":
    main()
