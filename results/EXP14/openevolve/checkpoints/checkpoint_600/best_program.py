"""Custom GDDR7-class die (0.25 Gb/mm2, 120 GB/s), UCIe-S d2d 1.79, 16 chips.
Measured best: 48 x 20 Gbit, 26 lanes @ FLOP/B 262 -> 0.8477 (13.89 kW prov).
Lanes@FLOP/B (48x20): 24@266 0.8458, 27@260 0.8469, 28@258 0.8455. 22/32 Gbit dies worse.
Trying 54 x 18 Gbit: same capacity (1.94 TB) and DRAM area, +12.5% BW; FLOP/B cut to 205
to hold power. Untested -- if infeasible lower FLOP/B to ~190, else revert to 48x20 @ 262.
Split weight-die + GDDR7-KV designs on 48 chips score ~0.33 -- avoid."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 18, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 54, "flop_per_byte": 205, "serdes_lanes": 26, "chips": 16}
