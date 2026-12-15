"""Render the decode-chassis video: each scene page is stepped frame by frame (window.seek(t)) in headless Chrome and
piped into ffmpeg with its narration, then the scenes are joined.

  python3 render.py                 # every scene listed in scenes.txt, then join -> out/decode_chassis_video.mp4
  python3 render.py s05 s06         # just these scenes (no join)
  python3 render.py --join          # join the existing scene clips
  python3 render.py --still s05 12.5   # one frame at t=12.5 s -> build/still_s05.png (layout checks)
Options: --fps 30 (default), --draft (960x540, 15 fps; fast check).
Scene page: scenes/<scene>.html, which loads ../lib/anim.js and defines window.build(tl).
Audio and cues: build/audio/<scene>.json and .wav (made by tts.py). A scene without narration needs window.DUR set.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
AUD, CLIPS, OUT = ROOT / "build" / "audio", ROOT / "build" / "clips", ROOT / "out"


def scene_list():
    return [l.split()[0] for l in (ROOT / "scenes.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]


def meta(sc):
    p = AUD / f"{sc}.json"
    return json.loads(p.read_text()) if p.exists() else None


def open_scene(page, sc, m):
    init = ""
    if m:
        init = f"window.CUES = {json.dumps(m['cues'])}; window.DUR = {m['dur']};"
        ref = ROOT / "build" / "audio_ref" / f"{sc}.json"          # cues of the voice the scene was timed against
        if ref.exists():
            r = json.loads(ref.read_text())
            init += f" window.CUES_REF = {json.dumps({'cues': r['cues'], 'dur': r['dur']})};"
    page.add_init_script(init)
    page.goto((ROOT / "scenes" / f"{sc}.html").as_uri())
    page.wait_for_function("window.sceneReady === true", timeout=60000)
    errs = page.evaluate("window.__errors || []")
    if errs:
        raise RuntimeError(f"{sc}: {errs}")
    return page.evaluate("window.DUR")


def render_scene(pw, sc, fps, draft):
    m = meta(sc)
    W, H = (960, 540) if draft else (1920, 1080)
    browser = pw.chromium.launch(channel="chrome")
    ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=0.5 if draft else 1)
    page = ctx.new_page()
    page.on("pageerror", lambda e: print(f"  [{sc}] page error: {e}"))
    dur = open_scene(page, sc, m)
    n = int(round(dur * fps))
    CLIPS.mkdir(parents=True, exist_ok=True)
    out = CLIPS / f"{sc}{'_draft' if draft else ''}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-"]
    if m:
        cmd += ["-i", str(AUD / f"{sc}.wav")]
    else:
        cmd += ["-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=24000:cl=mono"]
    cmd += ["-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-r", str(fps), "-vf", f"scale={W}:{H}", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n):
        page.evaluate(f"window.seek({i / fps})")
        ff.stdin.write(page.screenshot(type="jpeg", quality=93))
        if i and i % (fps * 20) == 0:
            print(f"  {sc}: {i}/{n} frames, {time.time() - t0:.0f} s")
    ff.stdin.close(); ff.wait()
    browser.close()
    print(f"{sc}: {dur:.1f} s, {n} frames in {time.time() - t0:.0f} s -> {out.name}")
    return out


def still(pw, sc, t):
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.on("pageerror", lambda e: print(f"  [{sc}] page error: {e}"))
    open_scene(page, sc, meta(sc))
    page.evaluate(f"window.seek({t})")
    p = ROOT / "build" / f"still_{sc}_{t:g}.png"
    page.screenshot(path=str(p))
    browser.close()
    print(p)


def join(draft=False):
    OUT.mkdir(parents=True, exist_ok=True)
    suffix = "_draft" if draft else ""
    lst = ROOT / "build" / f"concat{suffix}.txt"
    lst.write_text("".join(f"file '{CLIPS / (sc + suffix)}.mp4'\n" for sc in scene_list()))
    out = OUT / f"decode_chassis_video{suffix}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    print("wrote", out)


def main(argv):
    fps = 30
    draft = "--draft" in argv
    if draft:
        fps = 15
    if "--fps" in argv:
        fps = int(argv[argv.index("--fps") + 1])
    if "--join" in argv:
        return join(draft)
    with sync_playwright() as pw:
        if "--still" in argv:
            i = argv.index("--still")
            return still(pw, argv[i + 1], float(argv[i + 2]))
        names = [a for a in argv if not a.startswith("--") and not a.replace(".", "").isdigit()]
        for sc in names or scene_list():
            render_scene(pw, sc, fps, draft)
    if not names:
        join(draft)


if __name__ == "__main__":
    main(sys.argv[1:])
