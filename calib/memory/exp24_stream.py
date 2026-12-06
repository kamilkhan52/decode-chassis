"""Replay the frozen EXP24 traffic matrix with the pinned Ramulator2 library."""

import argparse
import csv
import json
import subprocess
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import ramulator


ROOT = Path(__file__).resolve().parents[2]
ANCHOR = json.loads(Path(__file__).with_name("exp24_anchor.json").read_text())
CHANNELS = ANCHOR["channels"] * 2
BURST_BYTES = 64
STREAM_BASES = (0, (1 << 30) + (8 << 10), (2 << 30) + (20 << 10))
WRITE_DELAY = 128
READ_COMMANDS = {"RD", "RDA"}
WRITE_COMMANDS = {"WR", "WRA"}
TRAFFIC = {"read": (1, 0), "non_temporal": (2, 1), "write_allocate": (3, 1)}


@dataclass(frozen=True)
class Setup:
    org: str = "DDR5_16Gb_x8"
    ranks: int = 2
    mapper: str = "MOP4CLXOR"
    queue_entries: int = 32
    groups_per_subchannel: int = 4096
    source_ticks: int = 16
    aligned_arrays: bool = False


CENTRAL = Setup()
SETUPS = {
    "central": CENTRAL,
    "single_rank_x8": replace(CENTRAL, org="DDR5_32Gb_x8", ranks=1),
    "single_rank_x4": replace(CENTRAL, org="DDR5_16Gb_x4", ranks=1),
    "column_first": replace(CENTRAL, mapper="RoBaRaCoCh"),
    "deeper_queues": replace(CENTRAL, queue_entries=64),
    "aligned_arrays": replace(CENTRAL, aligned_arrays=True),
    "longer_trace": replace(CENTRAL, groups_per_subchannel=8192),
    "faster_source": replace(CENTRAL, source_ticks=32),
}


def write_trace(path, pattern, setup):
    groups = setup.groups_per_subchannel
    bases = tuple(base & ~((1 << 21) - 1) for base in STREAM_BASES)
    if not setup.aligned_arrays:
        bases = STREAM_BASES
    with path.open("w") as stream:
        for group in range(groups):
            for channel in range(CHANNELS):
                offset = (group * CHANNELS + channel) * BURST_BYTES
                stream.write(f"LD {bases[0] + offset}\n")
                if pattern == "read":
                    continue
                stream.write(f"LD {bases[1] + offset}\n")
                if pattern == "non_temporal":
                    stream.write(f"ST {bases[2] + offset}\n")
                else:
                    stream.write(f"LD {bases[2] + offset}\n")
                    if group >= WRITE_DELAY:
                        previous = offset - WRITE_DELAY * CHANNELS * BURST_BYTES
                        stream.write(f"ST {bases[2] + previous}\n")
        if pattern == "write_allocate":
            for line in range((groups - WRITE_DELAY) * CHANNELS, groups * CHANNELS):
                stream.write(f"ST {bases[2] + line * BURST_BYTES}\n")


def simulation_config(trace, command_path, setup):
    dram = ramulator.dram.DDR5(
        org_preset=setup.org,
        timing_preset="DDR5_6400AN",
        rank=setup.ranks,
    )
    controllers = [
        ramulator.controller.GenericDDR(
            dram=dram,
            scheduler=ramulator.scheduler.FRFCFS(),
            refresh_manager=ramulator.refresh_manager.AllBank(),
            row_policy=ramulator.row_policy.Open(),
            addr_mapper=getattr(ramulator.addr_mapper, setup.mapper)(),
            read_buffer_size=setup.queue_entries,
            write_buffer_size=setup.queue_entries,
            controller_plugins=[ramulator.controller_plugin.CmdTraceRecorder(
                path=str(command_path)
            )],
        )
        for _ in range(CHANNELS)
    ]
    memory = ramulator.memory_system.GenericDRAM(
        clock_ratio=1,
        channel_mapper=ramulator.channel_mapper.CacheLineInterleave(),
        controllers=controllers,
    )
    frontend = ramulator.frontend.LoadStoreTrace(
        clock_ratio=setup.source_ticks,
        path=str(trace),
    )
    return {"frontend": frontend.to_config(), "memory_system": memory.to_config()}


def command_counts(command_path, first_cycle, end_cycle):
    counts = Counter()
    window = Counter()
    direction_changes = 0
    previous_direction = None
    with command_path.open() as stream:
        for row in csv.DictReader(stream):
            opcode = row["command"]
            counts[opcode] += 1
            if first_cycle <= int(row["clock"]) < end_cycle:
                window[opcode] += 1
                if opcode in READ_COMMANDS or opcode in WRITE_COMMANDS:
                    direction = opcode in WRITE_COMMANDS
                    if previous_direction is not None and direction != previous_direction:
                        direction_changes += 1
                    previous_direction = direction
    return counts, window, direction_changes


def data_counts(commands):
    return {
        "reads": sum(commands[opcode] for opcode in READ_COMMANDS),
        "writes": sum(commands[opcode] for opcode in WRITE_COMMANDS),
    }


def run_case(driver, directory, name, pattern, setup):
    trace = directory / "input.trace"
    commands = directory / "commands.csv"
    config = directory / "config.json"
    write_trace(trace, pattern, setup)
    config.write_text(json.dumps(simulation_config(trace, commands, setup)))
    stdout = subprocess.run(
        [str(driver), str(config)], check=True, text=True, stdout=subprocess.PIPE
    ).stdout
    stats = json.loads(stdout.splitlines()[-1])
    groups = setup.groups_per_subchannel * CHANNELS
    expected_reads, expected_writes = (groups * count for count in TRAFFIC[pattern])
    if (stats["accepted_reads"], stats["accepted_writes"]) != (expected_reads, expected_writes):
        raise ValueError(f"Trace acceptance mismatch for {name}/{pattern}: {stats}")
    if stats["transaction_bytes"] != BURST_BYTES:
        raise ValueError(f"Unexpected DDR5 transaction size: {stats}")

    first_cycle = stats["cycles"] // 10
    end_cycle = stats["cycles"] - first_cycle
    issued = Counter()
    window = Counter()
    by_channel = []
    direction_changes = 0
    for channel in range(CHANNELS):
        commands_for_channel, middle, changes = command_counts(
            commands.with_suffix(f".csv.ch{channel}"), first_cycle, end_cycle
        )
        issued.update(commands_for_channel)
        window.update(middle)
        by_channel.append(data_counts(middle))
        direction_changes += changes

    measured = data_counts(window)
    payload_by_channel = [sum(channel.values()) for channel in by_channel]
    channel_balance = min(payload_by_channel) / max(payload_by_channel)
    if channel_balance == 0:
        raise ValueError(f"No data from one subchannel in {name}/{pattern}")
    bandwidth = sum(measured.values()) * BURST_BYTES / ((end_cycle - first_cycle) * stats["tck_ns"])
    pin_bandwidth = (ANCHOR["channels"] * ANCHOR["payload_bits_per_channel"] / 8
                     * ANCHOR["rate_mt_s"] / 1000)
    if bandwidth > 1.002 * pin_bandwidth:
        raise ValueError(f"Observed payload exceeds the DDR5 pin rate in {name}/{pattern}")
    issued_data = data_counts(issued)
    return {
        "setup_name": name,
        "pattern": pattern,
        "setup": asdict(setup),
        "stats": stats,
        "middle_window_cycles": [first_cycle, end_cycle],
        "whole_trace_opcodes": dict(issued),
        "middle_window_opcodes": dict(window),
        "middle_window_per_subchannel": by_channel,
        "middle_window_direction_changes": direction_changes,
        "issued_over_accepted": (sum(issued_data.values()) / (expected_reads + expected_writes)),
        "middle_window_channel_balance_min_over_max": channel_balance,
        "middle_window_write_share": measured["writes"] / sum(measured.values()),
        "target_write_share": expected_writes / (expected_reads + expected_writes),
        "bus_gb_s": bandwidth,
        "program_gb_s": bandwidth * (0.75 if pattern == "write_allocate" else 1.0),
        "pin_gb_s": pin_bandwidth,
    }


def write_json(path, data):
    staging = path.with_suffix(".tmp")
    staging.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    staging.replace(path)


def summarize(cases):
    comparisons = []
    for host, measured in ANCHOR["hardware"].items():
        for benchmark, pattern, rate in [
            ("MLC all reads", "read", measured["read"]),
            ("MLC Triad-like", "non_temporal", measured["non_temporal"]),
            ("STREAM Triad", "non_temporal", measured["stream_triad"]),
            ("STREAM Triad", "write_allocate", measured["stream_triad"]),
        ]:
            prediction = cases["central", pattern]["program_gb_s"]
            error = prediction / rate - 1
            comparisons.append({
                "host": host, "benchmark": benchmark, "store_policy": pattern,
                "measured_gb_s": rate, "simulated_gb_s": prediction,
                "relative_error": error, "within_tolerance": abs(error) <= ANCHOR["error_limit"],
            })

    convergence = {
        f"{name}/{pattern}": case["bus_gb_s"] / cases["central", pattern]["bus_gb_s"] - 1
        for (name, pattern), case in cases.items()
        if name in {"longer_trace", "faster_source"}
    }
    valid_mix = {
        f"{name}/{pattern}": (
            abs(case["middle_window_write_share"] - case["target_write_share"])
            <= ANCHOR["write_share_error_limit"]
        )
        for (name, pattern), case in cases.items()
    }
    is_converged = all(abs(delta) <= ANCHOR["convergence_limit"] for delta in convergence.values())
    valid_mlc = all(
        valid_mix[f"{name}/{pattern}"]
        for name in ("central", "longer_trace", "faster_source")
        for pattern in ("read", "non_temporal")
    )
    valid_stream = all(
        valid_mix[f"{name}/{pattern}"]
        for name in ("central", "longer_trace", "faster_source")
        for pattern in ("non_temporal", "write_allocate")
    )
    mlc_agreement = all(row["within_tolerance"] for row in comparisons
                        if row["benchmark"].startswith("MLC"))
    stream_agreement = all(row["within_tolerance"] for row in comparisons
                           if row["benchmark"] == "STREAM Triad")
    ranges = {}
    for pattern in TRAFFIC:
        rates = [case["program_gb_s"] for (name, kind), case in cases.items()
                 if kind == pattern and valid_mix[f"{name}/{kind}"]]
        ranges[pattern] = [min(rates), max(rates)] if rates else None
    return {
        "anchor": ANCHOR,
        "comparisons": comparisons,
        "convergence_relative_deltas": convergence,
        "convergence_pass": is_converged,
        "valid_mix": valid_mix,
        "program_gb_s_ranges_with_valid_mix": ranges,
        "mlc_anchor_pass": is_converged and valid_mlc and mlc_agreement,
        "store_policy_independent_stream_pass": is_converged and valid_stream and stream_agreement,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--driver", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "results/EXP24")
    parser.add_argument("--setup", choices=SETUPS)
    parser.add_argument("--pattern", choices=TRAFFIC)
    args = parser.parse_args()

    driver = args.driver.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    cases = {}
    with tempfile.TemporaryDirectory(prefix="exp24-") as scratch:
        for name, setup in SETUPS.items():
            if args.setup and args.setup != name:
                continue
            for pattern in TRAFFIC:
                if args.pattern and args.pattern != pattern:
                    continue
                path = args.output / f"{name}_{pattern}.json"
                if path.exists():
                    case = json.loads(path.read_text())
                    if case["setup"] != asdict(setup) or case["pattern"] != pattern:
                        raise ValueError(f"Stored result for a different setup: {path}")
                else:
                    case = run_case(driver, Path(scratch), name, pattern, setup)
                    write_json(path, case)
                cases[name, pattern] = case
                print(f"{name:18} {pattern:14} {case['program_gb_s']:6.1f} GB/s", flush=True)
    if len(cases) == len(SETUPS) * len(TRAFFIC):
        write_json(args.output / "analysis.json", summarize(cases))


if __name__ == "__main__":
    main()
