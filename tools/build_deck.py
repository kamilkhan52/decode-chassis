#!/usr/bin/env python3
"""Build the decode-chassis deck from slide fragments in the vault.

Sources: <vault>/20_Research/Decode_Chassis/deck/slides/NN_name.html, each ONE <section class="slide" ...>.
A fragment containing <!--AUTO:STATUS--> gets the RESUME HERE / Running jobs / Blockers sections of
Decode_Chassis_Status.md rendered into it. {{BUILT}} anywhere is replaced by the build time.
Output: deck/Decode_Chassis_Deck.html (a single self-contained page, published as a private artifact).
Pure standard library, so the watchdog can run it without any model.
"""
import datetime as dt
import html
import pathlib
import re

PROJ = pathlib.Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis")
SLIDES = PROJ / "deck" / "slides"
OUT = PROJ / "deck" / "Decode_Chassis_Deck.html"
STATUS = PROJ / "Decode_Chassis_Status.md"


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    s = re.sub(r"\[\[([^\]|]+)(\|[^\]]+)?\]\]", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def md_to_html(md: str) -> str:
    out, para, in_list = [], [], False

    def flush():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []

    for raw in md.splitlines():
        line = raw.rstrip()
        m = re.match(r"^\s*[-*] (.*)", line)
        if m:
            flush()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + inline(m.group(1)) + "</li>")
            continue
        if in_list and line.startswith("  ") and line.strip():
            out[-1] = out[-1][:-5] + " " + inline(line.strip()) + "</li>"
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if not line.strip():
            flush()
        elif line.startswith("#"):
            flush()
            out.append("<h3>" + inline(line.lstrip("#").strip()) + "</h3>")
        else:
            para.append(line.strip())
    flush()
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def status_html() -> str:
    if not STATUS.exists():
        return "<p>No status note yet.</p>"
    text = STATUS.read_text()
    meta = re.search(r"^updated:\s*(.+)$", text, re.M)
    by = re.search(r"^updated_by:\s*(.+)$", text, re.M)
    parts = re.split(r"^## ", text, flags=re.M)
    keep = []
    for p in parts[1:]:
        title, _, body = p.partition("\n")
        if title.strip().lower() in ("resume here", "running jobs", "blockers", "where things stand"):
            keep.append(f"<div class='stbox'><h3>{inline(title.strip())}</h3>{md_to_html(body)}</div>")
    head = f"<p class='meta'>Status note updated {inline(meta.group(1)) if meta else '?'}" \
           f"{' by ' + inline(by.group(1)) if by else ''}</p>"
    return head + "<div class='stgrid'>" + "".join(keep) + "</div>"


CSS = r"""
/* VOICE work: a technical research deck read on a laptop or a phone
   IDEA an engineering review binder: numbered slides, findings first, sources under every number
   PICTURE per slide: diagrams and charts drawn by our scripts; cover shows GPU server vs memory chassis
   COLOUR white ground, ink #101418, warm yellow #ffd84a slab for the key figure, slate #4a5562, blue #1f5fbf for links/marks
   TYPE Manrope 700/800 for headings, Manrope 400/500 for text
   LAYOUT slide cards (16:9 on wide screens, natural height on phones) stacked vertically, slide index on top */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1317);--card:light-dark(#ffffff,#161b21);--ink:light-dark(#101418,#e9edf1);--mute:light-dark(#4a5562,#a3adb8);--line:light-dark(#d9dde2,#2b333c);--key:#ffd84a;--keyink:#101418;--blue:light-dark(#1f5fbf,#7fb0ff);--orange:light-dark(#c24f00,#ff9a4d);--soft:light-dark(#f3f5f7,#1c2229)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Manrope,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:1240px;margin:0 auto;padding-left:max(4vw,16px,env(safe-area-inset-left,0px));padding-right:max(4vw,16px,env(safe-area-inset-right,0px));padding-block:24px 64px}
header.top{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:baseline;justify-content:space-between;border-bottom:2px solid var(--ink);padding-bottom:12px;margin-bottom:20px}
header.top h1{font-size:clamp(22px,3vw,30px);line-height:1.1;letter-spacing:-.02em;margin:0;font-weight:800}
header.top .built{color:var(--mute);font-size:14px}
nav.idx{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px;margin-bottom:28px}
nav.idx a{color:var(--blue);text-decoration:none}
nav.idx a:hover{text-decoration:underline}
.slide{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:clamp(20px,3.4vw,48px);margin-bottom:28px;position:relative;scroll-margin-top:16px}
@media(min-width:900px){.slide{min-height:min(calc((min(100vw,1240px) - 8vw) * .5625),698px)}}
.slide .no{position:absolute;right:20px;bottom:14px;color:var(--mute);font-size:13px;font-variant-numeric:tabular-nums}
.slide h2{font-size:clamp(24px,3.2vw,38px);line-height:1.1;letter-spacing:-.02em;margin:0 0 18px;font-weight:800;max-width:30ch}
.slide h3{font-size:19px;margin:0 0 8px;font-weight:700}
.slide p,.slide li{font-size:17px;max-width:72ch}
.slide ul{padding-left:1.2em;margin:6px 0 12px}
.slide li{margin-bottom:6px}
.lead{font-size:clamp(18px,2vw,22px)!important;color:var(--mute);max-width:60ch}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:20px 36px}
.key{background:var(--key);color:var(--keyink);padding:18px 22px;border-radius:4px;display:inline-block}
.key .big{font-size:clamp(44px,7vw,80px);font-weight:800;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.key .cap{font-size:15px;font-weight:600;max-width:34ch}
.fig{width:100%;overflow-x:auto}
.fig svg{display:block;width:100%;height:auto;max-height:520px}
.fig svg text{font-family:Manrope,system-ui,sans-serif}
table{border-collapse:collapse;font-size:15px;width:100%}
th,td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{font-weight:700;border-bottom:2px solid var(--ink)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.scroll{overflow-x:auto}
.src{font-size:13px!important;color:var(--mute);border-top:1px solid var(--line);padding-top:8px;margin-top:22px;max-width:none!important}
.tag{display:inline-block;font-size:12px;font-weight:700;padding:1px 7px;border-radius:3px;background:var(--soft);color:var(--mute);white-space:nowrap}
.meta{color:var(--mute);font-size:14px!important}
.stgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:16px 28px}
.stbox{background:var(--soft);border-radius:4px;padding:14px 18px}
.stbox p,.stbox li{font-size:15px}
code{font-size:.9em;background:var(--soft);padding:0 4px;border-radius:3px;overflow-wrap:anywhere}
a{color:var(--blue)}
.phase{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:0;border-top:2px solid var(--ink)}
.phase div{padding:10px 12px 12px 0;border-right:1px solid var(--line)}
.phase div:last-child{border-right:none}
.phase b{display:block;font-size:15px}
.phase span{font-size:14px;color:var(--mute)}
.phase .now{box-shadow:inset 0 4px 0 var(--key)}
@media(max-width:600px){table{font-size:13px}th,td{padding:6px 4px}.slide .no{position:static;display:block;text-align:right}}
"""


def build() -> pathlib.Path:
    built = dt.datetime.now().astimezone()
    built_s = built.strftime("%Y-%m-%d %H:%M %Z")
    frags = sorted(SLIDES.glob("*.html"))
    sections, titles = [], []
    for i, f in enumerate(frags, 1):
        s = f.read_text()
        s = s.replace("{{BUILT}}", built_s)
        if "<!--AUTO:STATUS-->" in s:
            s = s.replace("<!--AUTO:STATUS-->", status_html())
        sid = re.search(r'id="([^"]+)"', s)
        sid = sid.group(1) if sid else f"s{i}"
        if 'id="' not in s.split(">", 1)[0]:
            s = s.replace("<section", f'<section id="{sid}"', 1)
        t = re.search(r"<h2[^>]*>(.*?)</h2>", s, re.S)
        titles.append((sid, re.sub(r"<[^>]+>", "", t.group(1)).strip() if t else sid))
        s = s.replace("</section>", f'<div class="no">{i} / {len(frags)}</div></section>', 1)
        sections.append(s)
    nav = " ".join(f'<a href="#{sid}">{i}. {html.escape(t)}</a>' for i, (sid, t) in enumerate(titles, 1))
    page = f"""<title>Decode Chassis Deck</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style>
<div class="wrap">
<header class="top"><h1>Decode chassis: memory-centric hardware for LLM decode</h1>
<span class="built">Deck built {built_s} · updated by autonomous agents</span></header>
<nav class="idx" aria-label="Slides">{nav}</nav>
{''.join(sections)}
</div>
"""
    OUT.write_text(page)
    return OUT


if __name__ == "__main__":
    p = build()
    print(f"deck built: {p} ({p.stat().st_size} bytes)")
