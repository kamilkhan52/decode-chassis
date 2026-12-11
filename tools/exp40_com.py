"""EXP40: COM (IEEE 802.3ck 100GBASE-KR1, Annex 93A) on public channels and on the EXP39 route classes.

Runs one COM job per process and writes results/EXP40/com/<job>.json; finished jobs are skipped on rerun.
Run with the EXP40 environment (PyChOpMarg 3.4.0, scikit-rf, pinned and unedited):

    ext/exp40-venv/bin/python -B tools/exp40_com.py calib            # public Intel cabled-backplane channels
    ext/exp40-venv/bin/python -B tools/exp40_com.py routes           # synthesised EXP39 route classes
    ext/exp40-venv/bin/python -B tools/exp40_com.py <job> [<job>...] # named jobs
Add --jobs N to run N jobs in parallel (default 3; the Mac cap is 4 workers).
"""
from __future__ import annotations

import glob
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "results" / "EXP40" / "com"
HECK = ROOT / "ext" / "exp40-dl"


def heck_channels(loss: str, variant: str) -> dict:
    """The Intel (Heck, Akinwale) 802.3ck cabled-backplane channel set: thru, 3 FEXT, 4 NEXT."""
    d = HECK / f"heck_3ck_01a_1118_cable_BKP_{loss}" / f"Cable_BKP_{loss}_{variant}"
    fs = sorted(glob.glob(str(d / "*.s4p")))
    if not fs:
        raise FileNotFoundError(d)
    return {"THRU": [f for f in fs if "thru" in f], "FEXT": [f for f in fs if "Fext" in f],
            "NEXT": [f for f in fs if "Next" in f]}


# Calibration set: every Heck channel with a published COM (docs/lit/K3b_com_references.md), plus the 20 dB
# channels used to test the route synthesis.
CALIB = {
    f"heck_{loss}_{var}": (loss, var)
    for loss, var in [("28dB", "0p575m_more_isi"), ("28dB", "0p575m"), ("16dB", "0p575m_more_isi"),
                      ("16dB", "0p575m"), ("20dB", "0p575m"), ("20dB", "0p995m_updated"),
                      ("28dB", "0p995_updated"), ("16dB", "0p995m_updated")]
}


def run_job(job: str, dfe: str = "fixed12") -> dict:
    out = OUT / f"{job}__{dfe}.json"
    if out.exists():
        return json.loads(out.read_text())
    import numpy as np
    from exp40_com_config import kr1, make_com
    from pychopmarg.common import OptMode
    t0 = time.time()
    if job in CALIB:
        chans = heck_channels(*CALIB[job])
        meta = {"source": "Heck/Akinwale 802.3ck cabled backplane", "files": chans}
    else:
        import exp40_routes
        chans, meta = exp40_routes.channels(job)
    if dfe == "fix":   # post-hoc corrected tool (addendum (d)): MATLAB cursor rule, Rx package order, noise cut-off,
        from exp40_com_config_fix import kr1_float, make_com_fix   # floating DFE taps
        c = make_com_fix(kr1_float(), chans, n_procs=1)
    else:
        c = make_com(kr1(dfe), chans, n_procs=1)
    com = float(c(opt_mode=OptMode.PRZF))
    r = c.com_rslts
    tx = [float(x) for x in c._tx_combs[c.tx_ix]]
    res = dict(job=job, dfe=dfe, com_db=round(com, 3),
               case_coms_db=[round(float(x), 3) for x in r.get("case_coms", [])],
               worst_case=("12 mm" if r.get("pkg_case") == 0 else "31/29 mm"),
               fom_db=round(float(c.fom_rslts.get("FOM", float("nan"))), 3),
               tx_ffe={"c(-3)": tx[0], "c(-2)": tx[1], "c(-1)": tx[2], "c(1)": tx[3]},
               g_dc=float(c.gDC), g_dc2=float(c.gDC2),
               dfe_taps=[round(float(x), 4) for x in np.atleast_1d(c.dfe_taps)],
               sigma_v={k: float(r[k]) for k in ("As", "Ani", "sigma_ISI", "sigma_XT", "sigma_J", "sigma_N",
                                                  "sigma_Tx") if k in r},
               il_nyquist_db=round(nyquist_il(c), 3), seconds=round(time.time() - t0, 1),
               meta=meta, tool="PyChOpMarg 3.4.0 (unedited) via tools/exp40_com_config.py")
    OUT.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    return res


def nyquist_il(c) -> float:
    """Channel-only insertion loss at 26.5625 GHz (ball to ball, without the COM packages)."""
    import numpy as np
    n = c._ntwks[0][0]
    i = int(np.argmin(abs(n.f - 26.5625e9)))
    return float(-20 * np.log10(abs(n.s[i, 1, 0])))


def main(argv):
    jobs_n = 3
    if "--jobs" in argv:
        k = argv.index("--jobs")
        jobs_n = int(argv[k + 1])
        argv = argv[:k] + argv[k + 2:]
    dfes = ["fixed12"]
    if "--fix" in argv:
        argv = [a for a in argv if a != "--fix"]
        dfes = ["fix"]
    if "--tail40" in argv:
        argv = [a for a in argv if a != "--tail40"]
        dfes = ["fixed12", "tail40"]
    if argv and argv[0] == "calib":
        jobs = list(CALIB)
    elif argv and argv[0] == "routes":
        import exp40_routes
        jobs = exp40_routes.job_names()
    else:
        jobs = argv
    todo = [(j, d) for j in jobs for d in dfes]
    os.nice(10) if os.getpriority(os.PRIO_PROCESS, 0) < 10 else None
    with ProcessPoolExecutor(max_workers=jobs_n) as ex:
        for res in ex.map(_run, todo):
            print(json.dumps({k: res[k] for k in ("job", "dfe", "com_db", "case_coms_db", "il_nyquist_db",
                                                   "seconds")}), flush=True)


def _run(jd):
    return run_job(*jd)


if __name__ == "__main__":
    main(sys.argv[1:])
