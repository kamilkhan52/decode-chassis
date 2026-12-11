"""EXP40 (b) analysis: gates T and S, route COM table and ruling. Reads results/EXP40/com/*.json (local runs plus the
Cashew array, synced) and writes results/EXP40/analysis.json.

Preregistered gates (experiments/EXP40_link_channel_and_switch_tray.md):
- T: fixed12 COM within +/-1.0 dB of the two COM 2.95 published values (Wu 802.3ck Oct 2020: 2.85, 5.75).
- S: synthesised Intel channels within +/-1.0 dB of the real files' COM on >= 3 of 4.
Post-hoc reading (both gates failed; written before the route results were read in full, see the note):
- tool bias t = published - tool on the three channels with published COM (mean, range);
- synthesis bias s(IL) = real - synthesised, linearly interpolated in channel loss between the four Intel pairs (clamped);
- route reference: a route "matches or beats a passing public channel" if its synthesised COM + s(IL) >= the tool's COM
  of the Intel 28 dB 0.575 m channel (published 3.07 dB: passes KR1). Raw synthesised COM is already conservative.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "results" / "EXP40"
C = {p.stem.replace("__fixed12", "").replace("__tail40", "+t40"): json.loads(p.read_text())
     for p in (D / "com").glob("*.json")}
PUBLISHED = {"heck_28dB_0p575m_more_isi": 2.85, "heck_16dB_0p575m_more_isi": 5.75, "heck_28dB_0p575m": 3.07}
GATE_T = ("heck_28dB_0p575m_more_isi", "heck_16dB_0p575m_more_isi")
PAIRS = {"s_heck_16dB_0p575m": "heck_16dB_0p575m", "s_heck_20dB_0p575m": "heck_20dB_0p575m",
         "s_heck_28dB_0p575m": "heck_28dB_0p575m", "s_heck_20dB_0p995m_updated": "heck_20dB_0p995m_updated"}
ROUTES = ("switch", "fullmesh", "torus", "mesh")
SCEN = ("sourced_low", "sourced_mid", "sourced_high", "cfg_mid", "cfg_high", "sourced_mid_svc", "sourced_high_svc",
        "cfg_high_svc")
REF = "heck_28dB_0p575m"


def com(k):
    return C[k]["com_db"] if k in C else None


def main():
    out = {}
    t = {k: {"tool": com(k), "published": v, "published_minus_tool": round(v - com(k), 3)}
         for k, v in PUBLISHED.items() if com(k) is not None}
    out["gate_T"] = {"channels": t, "pass": all(abs(t[k]["published_minus_tool"]) <= 1.0 for k in GATE_T if k in t),
                     "mean_bias_db": round(float(np.mean([v["published_minus_tool"] for v in t.values()])), 3)}
    pairs = []
    for s, r in PAIRS.items():
        if com(s) is not None and com(r) is not None:
            pairs.append({"synth": s, "real": r, "il_db": C[r]["il_nyquist_db"], "synth_com": com(s), "real_com": com(r),
                          "real_minus_synth": round(com(r) - com(s), 3)})
    pairs.sort(key=lambda p: p["il_db"])
    out["gate_S"] = {"pairs": pairs, "pass": sum(abs(p["real_minus_synth"]) <= 1.0 for p in pairs) >= 3,
                     "direction": "pessimistic" if all(p["real_minus_synth"] > 0 for p in pairs) else "mixed"}
    il = [p["il_db"] for p in pairs]
    bias = [p["real_minus_synth"] for p in pairs]

    def s_of(x):
        return float(np.interp(x, il, bias)) if pairs else 0.0
    ref = com(REF)
    rows = {}
    for r in ROUTES:
        for sc in SCEN:
            k = f"r_{r}_{sc}"
            if k not in C:
                continue
            v = C[k]
            corr = v["com_db"] + s_of(v["il_nyquist_db"])
            rows[k] = {"il_ball_to_ball_db": v["il_nyquist_db"], "com_synth_db": v["com_db"],
                       "case_coms_db": v["case_coms_db"], "synthesis_correction_db": round(s_of(v["il_nyquist_db"]), 3),
                       "com_corrected_tool_db": round(corr, 3),
                       "com_corrected_published_scale_db": round(corr + out["gate_T"]["mean_bias_db"], 3),
                       "raw_beats_reference": v["com_db"] >= ref, "corrected_beats_reference": corr >= ref}
    out["reference"] = {"channel": REF, "tool_com_db": ref, "published_com_db": PUBLISHED[REF],
                        "note": "Intel 28 dB 0.575 m cabled backplane; published COM 3.07 dB (Li 802.3ck Jul 2019) passes"}
    out["routes"] = rows
    by = lambda sc: [rows.get(f"r_{r}_{sc}") for r in ROUTES]
    out["ruling_inputs"] = {sc: {"all_routes_present": all(x is not None for x in by(sc)),
                                 "min_raw_com_db": min((x["com_synth_db"] for x in by(sc) if x), default=None),
                                 "min_corrected_tool_db": min((x["com_corrected_tool_db"] for x in by(sc) if x), default=None),
                                 "all_corrected_beat_reference": all(x["corrected_beats_reference"] for x in by(sc) if x)}
                            for sc in SCEN}
    (D / "analysis.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["gate_T"], indent=1))
    print(json.dumps(out["gate_S"], indent=1))
    for k, v in rows.items():
        print(f"{k:28s} IL {v['il_ball_to_ball_db']:6.2f}  synth {v['com_synth_db']:6.2f}  corr {v['com_corrected_tool_db']:6.2f}"
              f"  pubscale {v['com_corrected_published_scale_db']:6.2f}  beats_ref {v['corrected_beats_reference']}")


if __name__ == "__main__":
    main()
