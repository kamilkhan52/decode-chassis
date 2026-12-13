#!/usr/bin/env python3
"""Render Slides-deck slides to PNG and check their layout (decode chassis deck).

Reads the Slides artifact sources in the vault folder slides_deck/ (project/deck.json, project/deck.css,
project/slides/<id>.html), builds one 1920x1080 page per slide with the deck's Google fonts, maps every
`/_blob/<id>` image back to the local file in figs/ (through figs/assets.json), renders it with local Chrome
through Playwright, and writes slides_deck/shots/<id>.png.

Checks per slide (printed; exit code 1 if any ERROR):
  ERROR  content outside the 1920x1080 canvas, or flow content below y 952 (pinned footer excepted)
  ERROR  text under 24 px;  WARN text under 36 px outside footer / pills / captions / tables / cards
  ERROR  missing or unloaded image, data: URI, http(s) src, <text> inside an <svg>, svg > 52 KB
  ERROR  more than 200 elements, more than 24 pinned children in one container, aside > 4000 chars
  WARN   two text boxes that overlap (neither inside the other), headline over 16 words or 2 lines,
         a word wider than its box (a mid-word break in Slides)

Usage (from anywhere):
  python3 -B tools/deck_render.py                 # every slide in deck.json order (plus unlisted files)
  python3 -B tools/deck_render.py cover plan      # these slide ids only
  python3 -B tools/deck_render.py --sheet         # also write shots/contact.png (all shots, 4 per row)
  python3 -B tools/deck_render.py --quiet ...     # print only problems
"""
import json
import os
import re
import sys
from pathlib import Path

DECK = Path(os.environ.get("DECK_ROOT", "/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck"))  # DECK_ROOT: render a scratch copy
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 1920, 1080

BASE_CSS = """
html, body { margin:0; padding:0; background:#888; }
body { width:1920px; height:1080px; overflow:hidden; }
section { width:1920px; height:1080px; box-sizing:border-box; position:relative; overflow:visible; }
h1 { font-size:96px; font-weight:600; } h2 { font-size:64px; font-weight:600; } h3 { font-size:44px; font-weight:600; }
p { font-size:32px; }
x-shape, x-icon { display:block; }
aside { display:none !important; }
"""

CHECK_JS = r"""
() => {
  const sec = document.querySelector('section');
  const out = {errors: [], warns: [], info: {}};
  const all = sec.querySelectorAll('*');
  out.info.elements = all.length;
  if (all.length > 200) out.errors.push(`over 200 elements (${all.length})`);
  const TXT = ['P','H1','H2','H3','LI','TD','TH','SPAN','B','I','U','A'];
  const smallOK = (el) => el.closest('.kicker, .foot, .pill, .upd, .cap, table, .card, .lbl, .small, .ct, .cnote, .cwarn, .legend');
  const textBoxes = [];
  const label = (el) => (el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).split(' ').join('.') : '') +
                         ' "' + (el.textContent || '').trim().slice(0, 50) + '"');
  for (const el of all) {
    if (el.closest('svg') || el.closest('aside')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none') continue;
    const r = el.getBoundingClientRect();
    const pinned = cs.position === 'absolute';
    if (r.width > 0 && r.height > 0) {
      if (r.left < -1 || r.top < -1 || r.right > 1921 || r.bottom > 1081)
        out.errors.push(`outside canvas: ${label(el)} [${r.left|0},${r.top|0},${r.right|0},${r.bottom|0}]`);
      else if (!pinned && !el.closest('.foot') && r.bottom > 952 && TXT.includes(el.tagName))
        out.errors.push(`flow text below y 952 (footer band): ${label(el)} bottom ${r.bottom|0}`);
    }
    // own text?
    const own = Array.from(el.childNodes).some(n => n.nodeType === 3 && n.textContent.trim());
    if (own) {
      const fs = parseFloat(cs.fontSize);
      if (fs < 24) out.errors.push(`text ${fs}px < 24: ${label(el)}`);
      else if (fs < 36 && !smallOK(el)) out.warns.push(`text ${fs}px < 36 (main text): ${label(el)}`);
      if (['P','H1','H2','H3','LI','TD','TH'].includes(el.tagName)) {
        textBoxes.push({el, r});
        // mid-word break: a word wider than the box
        const words = (el.textContent || '').split(/\s+/).filter(Boolean);
        const longest = words.reduce((a, b) => b.length > a.length ? b : a, '');
        if (longest.length * 0.6 * fs > r.width + 4 && cs.whiteSpace !== 'nowrap' && r.width > 0)
          out.warns.push(`longest word "${longest}" may be wider than its box (${r.width|0}px): ${label(el)}`);
      }
    }
    if (el.tagName === 'IMG') {
      const src = el.getAttribute('src') || '';
      if (src.startsWith('data:')) out.errors.push('data: URI image');
      if (/^https?:/.test(src)) out.errors.push(`http image src ${src}`);
      if (!el.complete || el.naturalWidth === 0) out.errors.push(`image not loaded: ${el.getAttribute('data-orig') || src}`);
    }
    if (el.tagName === 'DIV') {
      const pinnedKids = Array.from(el.children).filter(c => getComputedStyle(c).position === 'absolute').length;
      if (pinnedKids > 24) out.errors.push(`div with ${pinnedKids} pinned children (> 24)`);
    }
  }
  for (const s of sec.querySelectorAll('svg')) {
    if (s.querySelector('text')) out.errors.push('svg contains <text> (labels must be <p> over it)');
    const kb = new Blob([s.outerHTML]).size / 1024;
    if (kb > 52) out.errors.push(`svg ${kb.toFixed(1)} KB > 52`);
  }
  const aside = sec.querySelector('aside');
  if (aside && aside.textContent.length > 4000) out.errors.push(`aside ${aside.textContent.length} chars > 4000`);
  // section-level overflow
  if (sec.scrollHeight > 1082) out.errors.push(`section content height ${sec.scrollHeight} > 1080`);
  // overlaps between text boxes (neither contains the other)
  for (let i = 0; i < textBoxes.length; i++) for (let j = i + 1; j < textBoxes.length; j++) {
    const a = textBoxes[i], b = textBoxes[j];
    if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
    const ix = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
    const iy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    if (ix > 4 && iy > 4) out.warns.push(`overlap: ${label(a.el)} × ${label(b.el)}`);
  }
  const h2 = sec.querySelector('h2, h1');
  if (h2) {
    const words = h2.textContent.trim().split(/\s+/).length;
    const lh = parseFloat(getComputedStyle(h2).lineHeight) || parseFloat(getComputedStyle(h2).fontSize) * 1.12;
    const lines = Math.round(h2.getBoundingClientRect().height / lh);
    out.info.headline_words = words; out.info.headline_lines = lines;
    if (h2.tagName === 'H2' && words > 16) out.warns.push(`headline ${words} words > 16`);
    if (h2.tagName === 'H2' && lines > 2) out.warns.push(`headline ${lines} lines > 2`);
  }
  // lowest flow content (for spacing reports)
  let maxb = 0;
  for (const el of sec.children) {
    if (el.tagName === 'ASIDE') continue;
    const cs = getComputedStyle(el); if (cs.position === 'absolute') continue;
    maxb = Math.max(maxb, el.getBoundingClientRect().bottom);
  }
  out.info.flow_bottom = Math.round(maxb);
  return out;
}
"""


def load_deck():
    idx = json.loads((DECK / "project/deck.json").read_text())
    css = (DECK / "project/deck.css").read_text()
    links = [f.get("href") for f in idx.get("faces", {}).values() if f.get("href")]
    order = list(idx.get("order", []))
    files = sorted(p.stem for p in (DECK / "project/slides").glob("*.html"))
    order += [f for f in files if f not in order]
    order = [o for o in order if (DECK / "project/slides" / f"{o}.html").exists()]
    return idx, css, links, order


def blob_map():
    p = DECK / "figs/assets.json"
    if not p.exists():
        return {}
    m = {}
    for name, rec in json.loads(p.read_text()).items():
        url = rec.get("url") if isinstance(rec, dict) else rec
        if url:
            m[url.lstrip("/")] = (DECK / "figs" / name).resolve().as_uri()
    return m


def page_html(slide_html, css, links, blobs, counter):
    def sub(mo):
        url = mo.group(2).lstrip("/")
        local = blobs.get(url)
        if local is None:
            return mo.group(0)
        return f'{mo.group(1)}"{local}" data-orig="/{url}"'
    slide_html = re.sub(r'(src=)"(/?_blob/[A-Za-z0-9]+)"', sub, slide_html)
    # figures not uploaded yet may be referenced as src="figs/<name>.png" (replace with the /_blob/ url before publishing)
    slide_html = re.sub(r'src="figs/([A-Za-z0-9_.-]+\.png)"',
                        lambda mo: f'src="{(DECK / "figs" / mo.group(1)).resolve().as_uri()}"', slide_html)
    head = "".join(f'<link rel="stylesheet" href="{h}">' for h in links)
    # page counter: start the counter so this slide shows its deck position
    pre = f"body {{ counter-reset: page {counter - 1}; }}"
    return (f"<!doctype html><html><head><meta charset='utf-8'>{head}<style>{BASE_CSS}{pre}\n{css}</style></head>"
            f"<body>{slide_html}</body></html>")


def contact_sheet(ids):
    from PIL import Image
    shots = [DECK / "shots" / f"{i}.png" for i in ids if (DECK / "shots" / f"{i}.png").exists()]
    if not shots:
        return
    tw, th, per = 480, 270, 4
    rows = (len(shots) + per - 1) // per
    sheet = Image.new("RGB", (per * (tw + 10) + 10, rows * (th + 10) + 10), (120, 120, 120))
    for k, p in enumerate(shots):
        im = Image.open(p).convert("RGB").resize((tw, th))
        sheet.paste(im, (10 + (k % per) * (tw + 10), 10 + (k // per) * (th + 10)))
    out = DECK / "shots" / "contact.png"
    sheet.save(out)
    print("wrote", out)


def main(argv):
    quiet = "--quiet" in argv
    sheet = "--sheet" in argv
    ids = [a for a in argv if not a.startswith("--")]
    idx, css, links, order = load_deck()
    targets = ids or order
    blobs = blob_map()
    (DECK / "shots").mkdir(exist_ok=True)
    tmp = DECK / "shots" / f"_page_{os.getpid()}.html"
    from playwright.sync_api import sync_playwright
    n_err = 0
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=["--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for sid in targets:
            f = DECK / "project/slides" / f"{sid}.html"
            if not f.exists():
                print(f"[{sid}] ERROR no such slide file"); n_err += 1; continue
            html = f.read_text()
            if len(re.findall(r"<section\b", html)) != 1:
                print(f"[{sid}] ERROR file must hold exactly one <section>")
            m = re.search(r'<section[^>]*\bid="([^"]+)"', html)
            if not m or m.group(1) != sid:
                print(f"[{sid}] ERROR section id does not equal the file name")
            if "data:image" in html:
                print(f"[{sid}] ERROR data: URI in slide"); n_err += 1
            pos = order.index(sid) + 1 if sid in order else 1
            tmp.write_text(page_html(html, css, links, blobs, pos))
            pg.goto(tmp.resolve().as_uri(), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            res = pg.evaluate(CHECK_JS)
            out = DECK / "shots" / f"{sid}.png"
            pg.screenshot(path=str(out), clip={"x": 0, "y": 0, "width": W, "height": H})
            n_err += len(res["errors"])
            status = "ERRORS" if res["errors"] else ("warnings" if res["warns"] else "ok")
            if not quiet or res["errors"] or res["warns"]:
                print(f"[{sid}] {status} · {res['info']} · {out}")
                for e in res["errors"]:
                    print(f"   ERROR {e}")
                for w in res["warns"][:25]:
                    print(f"   warn  {w}")
        br.close()
    tmp.unlink(missing_ok=True)
    if sheet:
        contact_sheet(targets)
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
