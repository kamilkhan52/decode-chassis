"""Render a deck_figs script to desktop and mobile SVG and print them as the legacy deck's figure block.

Every SVG id (and its url(#...) / href="#..." references) gets a per-slide prefix, so several inline SVGs can share one
HTML page. Usage:
    python3 -B tools/legacy_slide_svg.py deck_figs/<script>.py <slide-id> "<aria label>" > block.html
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render(script: Path, mobile: bool) -> str:
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "f.svg"
        cmd = [sys.executable, "-B", str(script), str(out)] + (["--mobile"] if mobile else [])
        subprocess.run(cmd, check=True, cwd=ROOT / "deck_figs")
        return out.read_text()


def prefix_ids(svg: str, prefix: str) -> str:
    svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>\s*", "", svg)
    svg = re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}-{m.group(1)}"', svg)
    svg = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}-{m.group(1)})", svg)
    svg = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{prefix}-{m.group(1)}"', svg)
    return svg


def block(script: Path, slide_id: str, label: str) -> str:
    parts = [f"""<style>
#{slide_id} .figure-mobile {{ display: none }}
@media (max-width: 580px) {{
  #{slide_id} .figure-desktop {{ display: none }}
  #{slide_id} .figure-mobile {{ display: block }}
}}
</style>"""]
    for kind, mobile in (("desktop", False), ("mobile", True)):
        svg = prefix_ids(render(script, mobile), f"{slide_id}-{kind}")
        svg = svg.replace("<svg ", f'<svg role="img" aria-label="{label}" ', 1)
        parts.append(f'<div class="fig figure-{kind}">{svg.strip()}\n</div>')
    return "\n".join(parts)


if __name__ == "__main__":
    print(block(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]))
