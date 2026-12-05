"""Pinned-OpenEvolve identity check (Search track S0; the Vidur-RL EXP102 pattern, evolve/oe102/run102.py).

Upstream OpenEvolve v0.4.1, commit 73448d715968b3578d8458b16295e827edd2b6bf, cloned to ext/openevolve and installed
non-editable into .venv-oe. No OpenEvolve file is edited. Every search stage calls check_identity() first and writes
the result next to its outputs. Vidur's EXP102 recorded package_sha256 989eb4ce...d78554a for the same tag.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OE_DIR = ROOT / "ext" / "openevolve"
OE_VERSION = "0.4.1"
OE_COMMIT = "73448d715968b3578d8458b16295e827edd2b6bf"
VIDUR_SHA = "989eb4ce7c6e222dcbbe9fc3bbb630b236fa428532254d6ab38056643d78554a"


def _tree(d: Path) -> dict:
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def oe_identity(oe_dir: Path = OE_DIR) -> dict:
    import openevolve
    pkg = Path(openevolve.__file__).resolve().parent
    inst, src = _tree(pkg), _tree(oe_dir / "openevolve")
    h = hashlib.sha256()
    for k, v in inst.items():
        h.update(f"{k}\0{v}\n".encode())
    head = (oe_dir / ".git" / "HEAD").read_text().strip()
    return {"version": openevolve.__version__, "commit": head, "clone_clean": inst == src, "package_dir": str(pkg),
            "package_files": len(inst), "package_sha256": h.hexdigest(), "same_as_vidur_exp102": h.hexdigest() == VIDUR_SHA}


def check_identity(oe_dir: Path = OE_DIR) -> dict:
    got = oe_identity(oe_dir)
    bad = [k for k, ok in (("version", got["version"] == OE_VERSION), ("commit", got["commit"] == OE_COMMIT),
                           ("clone_clean", got["clone_clean"])) if not ok]
    if bad:
        raise SystemExit(f"OpenEvolve identity check failed: {bad} {got}")
    return got


if __name__ == "__main__":
    print(json.dumps(check_identity(), indent=1))
    sys.exit(0)
