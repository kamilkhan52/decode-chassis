"""Music beds for the video, composed by Google Lyria 4 through OpenRouter (Kamil 2026-12-16: "music from Google",
the style of voice_trials/mix_01: warm synth pads, soft arpeggio, felt piano, sub bass, no drums, ducked under the voice).
Spec: music/music.json {"base": prompt, "beds": {name: mood}}. Output music/<name>.mp3 (skips existing files).
Run: python3 gen_music.py [music/music.json]"""
import base64, json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent
spec_p = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "music" / "music.json"
spec = json.loads(spec_p.read_text())
KEY = next(l.split("=", 1)[1].strip().strip('"\'') for l in (Path.home() / ".hermes/.env").read_text().splitlines()
           if l.startswith("OPENROUTER_API_KEY="))

def make(item):
    name, mood = item
    out = spec_p.parent / f"{name}.mp3"
    if out.exists():
        return f"{name}: exists"
    body = {"model": spec.get("model", "google/lyria-4"), "modalities": ["audio", "text"], "stream": True,
            "messages": [{"role": "user", "content": spec["base"] + " Mood of this piece: " + mood}]}
    for attempt in range(3):
        try:
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
            chunks, text = [], ""
            with urllib.request.urlopen(req, timeout=900) as r:
                for raw in r:
                    ln = raw.decode().strip()
                    if not ln.startswith("data:") or ln[5:].strip() in ("", "[DONE]"):
                        continue
                    c = json.loads(ln[5:])
                    if c.get("error"):
                        raise RuntimeError(c["error"])
                    d = (c.get("choices") or [{}])[0].get("delta", {})
                    if (d.get("audio") or {}).get("data"):
                        chunks.append(base64.b64decode(d["audio"]["data"]))
                    text += d.get("content") or ""
            if chunks:
                out.write_bytes(b"".join(chunks))
                (spec_p.parent / f"{name}.txt").write_text(text)
                return f"{name}: {sum(map(len, chunks)) // 1024} KB"
        except Exception as e:  # noqa: BLE001
            err = e
    return f"{name}: FAILED {err}"

with ThreadPoolExecutor(5) as ex:
    for r in ex.map(make, spec["beds"].items()):
        print(r, flush=True)
