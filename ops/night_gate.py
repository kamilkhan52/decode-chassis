#!/usr/bin/env python3
"""Nightly run window for the decode-chassis watchdog (Kamil 2026-12-10).

Reads ops/state/NIGHTLY (key=value lines: start_h, end_h, max_limits). Prints one line for the watchdog:
  outside <next_start_epoch>          not in the window
  done <count> <next_start_epoch>     in the window, but Claude hit its 5-hour limit max_limits times this night
  run <count> <window_end_epoch>      in the window, keep working
A limit counts once per event: Claude sessions (either lane) that ended on "limit" after running >= 300 s (real work
reached the limit, not an immediate refusal while still limited), with endings within 30 min merged into one event.
"""
import datetime as dt, sys
from pathlib import Path

ST = Path("/Users/kamil/decode-chassis/ops/state")
cfg = dict(start_h=23, end_h=5, max_limits=2)
for line in (ST / "NIGHTLY").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1); cfg[k.strip()] = int(v.strip())
now = dt.datetime.now()
today_start = now.replace(hour=cfg["start_h"], minute=0, second=0, microsecond=0)
if now.hour >= cfg["start_h"]:
    nstart = today_start
elif now.hour < cfg["end_h"]:
    nstart = today_start - dt.timedelta(days=1)
else:
    print("outside", int(today_start.timestamp())); sys.exit()
nend = (nstart + dt.timedelta(days=1)).replace(hour=cfg["end_h"])
ends = []
for f in ("sessions.tsv", "deck_sessions.tsv"):
    p = ST / f
    if not p.exists():
        continue
    for row in p.read_text().splitlines():
        c = row.split("\t")
        if len(c) < 4 or c[1] != "claude" or c[2] != "limit":
            continue
        try:
            t0 = dt.datetime.strptime(c[0], "%Y-%m-%d %H:%M:%S"); dur = int(c[3])
        except ValueError:
            continue
        end = t0 + dt.timedelta(seconds=dur)
        if dur >= 300 and end >= nstart:
            ends.append(end)
events, last = 0, None
for e in sorted(ends):
    if last is None or (e - last).total_seconds() > 1800:
        events += 1
    last = e
nxt = int((nstart + dt.timedelta(days=1)).timestamp())
if events >= cfg["max_limits"]:
    print("done", events, nxt)
else:
    print("run", events, int(nend.timestamp()))
