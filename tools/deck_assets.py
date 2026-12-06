#!/usr/bin/env python3
"""Track uploaded deck figures in slides_deck/figs/assets.json (file name -> sha256 -> /_blob/ url).

  python3 -B tools/deck_assets.py pending            # figures new or changed since their last upload
  python3 -B tools/deck_assets.py record NAME URL    # after an upload: store URL and the current sha256 of figs/NAME
  python3 -B tools/deck_assets.py record-batch FILE  # lines "NAME URL" (e.g. pasted from the upload result)
  python3 -B tools/deck_assets.py url NAME           # print the url
  python3 -B tools/deck_assets.py swap               # replace superseded urls (kept under "prev") in slide files
"""
import hashlib, json, sys
from pathlib import Path
FIGS = Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck/figs")
DB = FIGS / "assets.json"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(): return json.loads(DB.read_text()) if DB.exists() else {}
def save(d): DB.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")

def rec(d, n, u):
    old = d.get(n, {})
    prev = list(old.get("prev", []))
    if old.get("url") and old["url"] != u: prev.append(old["url"])
    d[n] = {"url": u, "sha256": sha(FIGS / n), "prev": prev}

def swap():
    """Replace superseded figure urls in every slide file with the current ones."""
    d = load(); slides = FIGS.parent / "project/slides"
    for f in sorted(slides.glob("*.html")):
        t = f.read_text(); t0 = t
        for n, r in d.items():
            for old in r.get("prev", []):
                t = t.replace(old, r["url"])
        if t != t0: f.write_text(t); print("swapped urls in", f.name)

def main(a):
    d = load()
    if a[0] == "pending":
        for p in sorted(FIGS.glob("*.png")):
            r = d.get(p.name)
            if not r or r.get("sha256") != sha(p): print(p.name, "new" if not r else "changed")
    elif a[0] == "record":
        rec(d, a[1], a[2]); save(d)
    elif a[0] == "record-batch":
        for line in Path(a[1]).read_text().splitlines():
            if line.strip():
                n, u = line.split()[:2]; rec(d, n, u)
        save(d)
    elif a[0] == "swap":
        swap()
    elif a[0] == "url":
        print(d[a[1]]["url"])
if __name__ == "__main__": main(sys.argv[1:])
