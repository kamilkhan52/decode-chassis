#!/usr/bin/env python3
"""Slide-number references that survive reordering (deck lane, 13 Dec 2026).

Write a reference to another slide as [[slide_id]] in a slide file (face or notes). This tool turns it into
<span data-ref="slide_id">N</span>, where N is the slide's position in project/deck.json "order", and renumbers every
existing data-ref span, so inserting, removing or moving slides never breaks a reference. Run it after any change to
the order and after writing new references:

  python3 -B tools/deck_refs.py                 # rewrite references in the vault deck (prints the files it changed)
  python3 -B tools/deck_refs.py --dir DIR       # DIR = a folder holding deck.json and slides/ (e.g. a scratch copy)
  python3 -B tools/deck_refs.py --check         # change nothing; list unknown ids and bare slide numbers on faces

Bare numbers ("slide 64", "(65, 69)") on a face are reported by --check; convert them to [[id]].
"""
import json, re, sys
from pathlib import Path

DECK = Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck/project")
TOKEN = re.compile(r"\[\[([a-z0-9_]+)\]\]")
SPAN = re.compile(r'<span data-ref="([a-z0-9_]+)">\d*</span>')
BARE = re.compile(r"(?<![\w.])[Ss]lides?\s+\d{1,2}\b|\((?:\d{1,2}(?:\s*[,–-]\s*|\)))+|;\s*\d{1,2}\)")  # "; 38)" (r37)


def run(d: Path, check: bool) -> int:
    order = json.loads((d / "deck.json").read_text())["order"]
    pos = {sid: i + 1 for i, sid in enumerate(order)}
    bad = 0
    for sid in order:
        f = d / "slides" / f"{sid}.html"
        t0 = f.read_text()

        def sub(m):
            nonlocal bad
            ref = m.group(1)
            if ref not in pos:
                bad += 1
                print(f"{sid}: unknown slide id '{ref}'")
                return m.group(0)
            return f'<span data-ref="{ref}">{pos[ref]}</span>'

        t = SPAN.sub(sub, TOKEN.sub(sub, t0))
        if check:
            face = re.sub(r"<aside>.*?</aside>", "", t, flags=re.S)
            face = re.sub(r'alt="[^"]*"', "", face)
            face = SPAN.sub("", face)
            for m in BARE.finditer(re.sub(r"<[^>]+>", " ", face)):
                print(f"{sid}: bare reference? '{m.group(0)}'")
        elif t != t0:
            f.write_text(t)
            print("refs updated:", f.name)
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    d = Path(a[a.index("--dir") + 1]) if "--dir" in a else DECK
    sys.exit(run(d, "--check" in a))
