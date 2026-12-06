#!/usr/bin/env python3
"""Track uploaded deck figures in slides_deck/figs/assets.json (file name -> sha256 -> /_blob/ url).

  python3 -B tools/deck_assets.py pending            # figures new or changed since their last upload
  python3 -B tools/deck_assets.py record NAME URL    # after an upload: store URL and the current sha256 of figs/NAME
  python3 -B tools/deck_assets.py record-batch FILE  # lines "NAME URL" (e.g. pasted from the upload result)
  python3 -B tools/deck_assets.py url NAME           # print the url
"""
import hashlib, json, sys
from pathlib import Path
FIGS = Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck/figs")
DB = FIGS / "assets.json"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(): return json.loads(DB.read_text()) if DB.exists() else {}
def save(d): DB.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")

def main(a):
    d = load()
    if a[0] == "pending":
        for p in sorted(FIGS.glob("*.png")):
            r = d.get(p.name)
            if not r or r.get("sha256") != sha(p): print(p.name, "new" if not r else "changed")
    elif a[0] == "record":
        d[a[1]] = {"url": a[2], "sha256": sha(FIGS / a[1])}; save(d)
    elif a[0] == "record-batch":
        for line in Path(a[1]).read_text().splitlines():
            if line.strip():
                n, u = line.split()[:2]; d[n] = {"url": u, "sha256": sha(FIGS / n)}
        save(d)
    elif a[0] == "url":
        print(d[a[1]]["url"])
if __name__ == "__main__": main(sys.argv[1:])
