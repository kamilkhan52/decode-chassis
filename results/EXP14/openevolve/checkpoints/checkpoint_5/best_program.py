"""Custom DRAM die (GDDR7-class datapath, 0.25 Gb/mm2, 120 GB/s) on a UCIe-S link; 32 dies/chip, 20 chips.
Compute nudged up 320 -> 328 FLOP/B: DeepSeek-R1 is partly compute-bound (288 lost ~7% there), and the
provisioned-power headroom (13.63 kW at 320, ~0.023 kW per FLOP/B unit) allows ~13.8 kW, safely under 14."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 32, "flop_per_byte": 328, "serdes_lanes": 24, "chips": 20}
