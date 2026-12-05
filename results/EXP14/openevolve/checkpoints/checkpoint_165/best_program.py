"""HBM-class custom DRAM (0.198 Gb/mm2, 150 GB/s/die), UCIe-S, 48 dies/chip, 24 lanes, 14 chips @244.
Measured (18 Gbit dies): d2d 1.79 -> 0.8874 (13.98 kW prov.), d2d 1.6 -> 0.8870; 14@238 0.8856;
15@215 0.8799; 13@250 0.8573. GDDR7 commodity best 0.5591; GDDR7-class custom best 0.8037.
GDDR7-class custom 20->24 Gbit (+20% capacity) lost 2.7%: DRAM area cost outweighs KV capacity.
Experiment: 16 Gbit dies (-11% DRAM area/price, 1.34 TB still holds weights+KV). Unverified;
fallback 18 Gbit."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 16, "bit_density_gbit_mm2": 0.198,
                       "bandwidth_per_die_gbs": 150.0, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 244, "serdes_lanes": 24, "chips": 14}
