#!/usr/bin/env python3
"""Run the frozen EXP25 CACTI fixtures and compare whole die with whole die."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile


PIN = "1ffd8dfb10303d306ecd8d215320aea07651e878"
PLANAR_FIXTURE = "2DDRAM_micron1Gb.cfg"
STACK_FIXTURE = "3DDRAM_Samsung3D8Gb_extened.cfg"
PRIMARY = "ddr5_32nm_512r"
ECC_RATIO = 8 / 128
ERROR_LIMIT = 0.20
LEGACY_DIE_MM2 = {"micron_ddr3": 100.22, "samsung_ddr3_stack": 98.1}
ANCHORS = {
    "sk_hynix_1b": {"die_mm2": 37.98, "cell_um2": 0.00125, "cell_scope": "DDR5"},
    "micron_1beta": {"die_mm2": 36.00, "cell_um2": 0.00133, "cell_scope": "LPDDR5 process proxy"},
}
CELL_UM2 = {32: 0.006144, 22: 0.001936}
FIELDS = {
    "gibit_total": "Total memory size (Gb)",
    "banks": "Number of banks",
    "node_nm": "Technology size (nm)",
    "row_bits": "Page size (bits)",
    "burst_depth": "Burst depth",
    "io_width": "Chip IO width",
    "ndwl": "Best Ndwl",
    "ndbl": "Best Ndbl",
    "rows": "# rows in subarray",
    "columns": "# columns in subarray",
    "core_mm2": "DRAM core area",
    "die_mm2": "DRAM area per die",
    "cell_pct_of_die": "Area efficiency",
}


def modern_config(template: str, node: int, rows: int, generic_ecc: bool) -> str:
    overrides = {
        "-size (Gb)": "16",
        "-UCA bank count": "32",
        "-technology (u)": f"{node / 1000:.3f}",
        "-page size (bits)": "8192",
        "-burst depth": "16",
        "-IO width": "8",
        "-system frequency (MHz)": "3200",
        "-Add ECC -": '"true"' if generic_ecc else '"false"',
        "-Ndbl": str(65536 // rows),
    }
    for key, value in overrides.items():
        template, count = re.subn(rf"^{re.escape(key)} .*$", f"{key} {value}", template, flags=re.M)
        if count != 1:
            raise ValueError(f"Expected one active input for {key}, found {count}")
    return template


def scalar(output: str, label: str) -> float:
    match = re.search(rf"^\s*{re.escape(label)}:\s*(\S+)", output, flags=re.M)
    if match is None:
        raise ValueError(f"Missing CACTI output field {label}")
    value = float(match[1].rstrip("%"))
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"Invalid CACTI output field {label}: {value}")
    return value


def run_case(name: str, config: str, cacti: Path, source: Path, output: Path,
             positional: Path | None) -> dict:
    target = output / name
    target.mkdir(parents=True, exist_ok=True)
    (target / "input.cfg").write_text(config)
    with tempfile.TemporaryDirectory(prefix="exp25-cacti-") as tmp:
        work = Path(tmp)
        for item in ("tech_params", "contention.dat"):
            (work / item).symlink_to(source / item)
        (work / "input.cfg").write_text(config)
        run = subprocess.run([str(cacti), "-infile", "input.cfg"], cwd=work,
                             text=True, capture_output=True, timeout=60)
        (target / "stdout.txt").write_text(run.stdout)
        if run.stderr:
            (target / "stderr.txt").write_text(run.stderr)
        if (work / "input.cfg.out").exists():
            (target / "upstream.csv").write_bytes((work / "input.cfg.out").read_bytes())
        if run.returncode:
            return {"error": f"CACTI exited with code {run.returncode}"}
        try:
            result = parse_result(run.stdout)
        except ValueError as exc:
            return {"error": str(exc)}
        if positional is not None:
            verify_positional(config, result, positional, work, target)
    return result


def parse_result(stdout: str) -> dict:
    result = {key: scalar(stdout, label) for key, label in FIELDS.items()}
    tiers = int(scalar(stdout, "Stacked die count")) if "Stacked die count:" in stdout else 1
    result["dies"] = tiers
    result["payload_bits_per_die"] = int(math.prod(result[k] for k in ("banks", "ndwl", "ndbl", "rows", "columns")))
    if result["payload_bits_per_die"] * tiers != result["gibit_total"] * 2**30:
        raise ValueError("CACTI subarray geometry does not reproduce total user capacity")
    result["cell_mm2"] = result["die_mm2"] * result["cell_pct_of_die"] / 100
    if not result["cell_mm2"] < result["core_mm2"] < result["die_mm2"]:
        raise ValueError("CACTI component areas are not nested")
    if tiers > 1:
        result["tsv_mm2"] = scalar(stdout, "TSV area overhead")
        result["core_without_tsv_mm2"] = result["core_mm2"] - result["tsv_mm2"]
    return result


def verify_positional(config: str, row: dict, binary: Path, work: Path, target: Path) -> None:
    """The original 3DD CLI initializes TSV selection before the solver and skips MemCAD."""
    frequency = int(re.search(r"^-system frequency \(MHz\) (\d+)", config, flags=re.M)[1])
    ecc = int('-Add ECC - "true"' in config)
    args = [
        int(row["gibit_total"]), 128, 1, 1, 0, 0, 0, 0, int(row["banks"]), row["node_nm"],
        64, 0, 42, 2, 0, 1, 0, 0, 0, 0, 10, 50, 100000, 100000, 1000000, 100000,
        2, 350, 5, 4, 1, 0, 0, 1, 1, 2, 1, 0, 0,
        int(row["row_bits"]), 4, 1, 1, 30, 1, int(row["ndwl"]), int(row["ndbl"]), 1, 1, 1, 1,
        ecc, 1, int(row["burst_depth"]), int(row["io_width"]), frequency, 0, row["dies"], 1, 1, 1, 1, 0,
    ]
    verify = subprocess.run([str(binary), *map(str, args)], cwd=work,
                            text=True, capture_output=True, timeout=60, check=True)
    if verify.stderr or parse_result(verify.stdout) != row:
        raise ValueError(f"Positional replay disagrees for {target.name}: {verify.stderr}")
    (target / "positional_argv.json").write_text(json.dumps(args) + "\n")


def complete_fixture(config: str, io_defaults: str) -> str:
    """Supply inputs used by CACTI 7's I/O and MemCAD paths before the array model."""
    # The stack fixture repeats UCA with a zero meant for the NUCA input.
    config = config.replace("-UCA bank count 0", "-NUCA bank count 0")
    projection = "" if re.search(r"^-TSV projection ", config, flags=re.M) else "-TSV projection 1\n"
    return ('-print option "normal"\n' + config + "\n" + projection
            + '-search port 0\n-dram ecc "NO_ECC"\n-dram dimm "UDIMM"\n-verbose "F"\n'
            + io_defaults)


def transfer(row: dict, anchor: dict, ecc_enabled: bool) -> dict:
    legacy_cell_um2 = CELL_UM2[row["node_nm"]]
    payload_cell_mm2 = row["payload_bits_per_die"] * legacy_cell_um2 / 1e6
    expected_cell_mm2 = payload_cell_mm2 * (1.125 if ecc_enabled else 1.0)
    if not math.isclose(row["cell_mm2"], expected_cell_mm2, rel_tol=0.0001):
        raise ValueError(f"CACTI cell area and geometry disagree: {row}")
    scale = anchor["cell_um2"] / legacy_cell_um2
    payload_mm2 = payload_cell_mm2 * scale
    check_mm2 = payload_mm2 * ECC_RATIO
    core_periphery = row["core_mm2"] - expected_cell_mm2
    # io.cc adds 0.65 × raw modeled cell area to the core in rank-level mode.
    global_allowance = row["die_mm2"] - row["core_mm2"]
    if not math.isclose(global_allowance, 0.65 * expected_cell_mm2, rel_tol=0.0001):
        raise ValueError(f"CACTI whole-die allowance changed: {row}")
    cases = {}
    for label, power in (("central", 1.0), ("slower_periphery", 0.5), ("unscaled_periphery", 0.0)):
        periphery_scale = scale ** power
        core_mm2 = payload_mm2 + check_mm2 + core_periphery * periphery_scale
        die_mm2 = core_mm2 + global_allowance * periphery_scale
        cases[label] = {
            "core_mm2": core_mm2,
            "bank_circuits_mm2": core_periphery * periphery_scale,
            "die_allowance_mm2": global_allowance * periphery_scale,
            "die_mm2": die_mm2,
            "signed_error": die_mm2 / anchor["die_mm2"] - 1,
        }
    return {
        "cell_scale": scale,
        "payload_cells_mm2": payload_mm2,
        "ecc_cells_mm2": check_mm2,
        "silicon_remainder_above_cell_area_mm2": anchor["die_mm2"] - payload_mm2 - check_mm2,
        "analytic_50pct_die_mm2": 2 * (payload_mm2 + check_mm2),
        **cases,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="clean pinned upstream checkout")
    parser.add_argument("binary", type=Path, help="CACTI 7 executable")
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify-positional", type=Path, help="second CACTI executable for the original 3DD CLI")
    args = parser.parse_args()
    source = args.source.resolve()
    version = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if version != PIN:
        raise ValueError(f"Expected upstream {PIN}, found {version}")
    subprocess.run(["git", "-C", str(source), "diff", "--quiet", "HEAD", "--"], check=True)
    planar = (source / PLANAR_FIXTURE).read_text()
    cache = (source / "cache.cfg").read_text()
    io_defaults = cache[cache.index('-dram_type "DDR3"'):].replace("-dram_type ", "-dram type ")
    configs = {"micron_ddr3": planar, "samsung_ddr3_stack": (source / STACK_FIXTURE).read_text()}
    for node, rows, ecc in [(32, 512, False), (32, 256, False), (32, 1024, False),
                            (22, 512, False), (32, 512, True)]:
        name = f"ddr5_{node}nm_{rows}r" + ("_generic_ecc" if ecc else "")
        configs[name] = modern_config(planar, node, rows, ecc)
    result = dict(cacti_commit=version, primary_case=PRIMARY, error_limit=ERROR_LIMIT, anchors=ANCHORS, cases={})
    positional = args.verify_positional.resolve() if args.verify_positional else None
    for name, config in configs.items():
        config = complete_fixture(config, io_defaults)
        row = run_case(name, config, args.binary.resolve(), source, args.output, positional)
        if "error" not in row:
            if name in LEGACY_DIE_MM2:
                row["paper_die_mm2"] = LEGACY_DIE_MM2[name]
                row["signed_error"] = row["die_mm2"] / row["paper_die_mm2"] - 1
            else:
                row["transfers"] = {part: transfer(row, anchor, name.endswith("_generic_ecc"))
                                    for part, anchor in ANCHORS.items()}
        result["cases"][name] = row
        print(name, row.get("error", row.get("die_mm2")), flush=True)
    primary = result["cases"][PRIMARY]
    result["positional_verified"] = positional is not None and all("error" not in row for row in result["cases"].values())
    result["planar_gate_passed"] = "error" not in primary and all(
        abs(part[scaling]["signed_error"]) <= ERROR_LIMIT
        for part in primary["transfers"].values()
        for scaling in ("central", "slower_periphery")
    )
    (args.output / "analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
