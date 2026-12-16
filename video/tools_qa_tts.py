"""QA for narration: transcribe every line (faster-whisper small, local) and compare it with the script line.
Numbers and acronyms are normalised away on both sides (spelled vs digits); lines under the threshold are listed.
Run: uv run --with faster-whisper --with numpy --with soundfile python tools_qa_tts.py [scene ...]"""
import json, re, sys, difflib
from pathlib import Path
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
ROOT = Path(__file__).resolve().parent
NUM = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
          "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion "
          "trillion point half quarter third thirds a an the and of".split())
def norm(t):
    t = t.lower().replace("-", " ").replace("%", " percent ")
    t = re.sub(r"([a-z])(\d)|(\d)([a-z])", lambda m: " ".join(x for x in m.groups() if x), t)
    w = re.sub(r"[^a-z0-9 ]", " ", t).split()
    w = [x for x in w if not x.isdigit() and x not in NUM]
    out, run = [], ""                          # join runs of single letters (d d r -> ddr)
    for x in w + [""]:
        if len(x) == 1:
            run += x; continue
        if run: out.append(run); run = ""
        if x: out.append(x)
    return out
m = WhisperModel("small", device="cpu", compute_type="int8")
thr = 0.85
scenes = sys.argv[1:] or sorted(p.stem for p in (ROOT / "build/audio").glob("s*.json"))
bad = []
for sc in scenes:
    meta = json.loads((ROOT / "build/audio" / f"{sc}.json").read_text())
    a, sr = sf.read(ROOT / "build/audio" / f"{sc}.wav", dtype="float32")
    cues = meta["cues"] + [meta["dur"]]
    for i, line in enumerate(meta["lines"]):
        seg = a[int(cues[i] * sr): int(cues[i + 1] * sr)]
        seg16 = np.interp(np.arange(0, len(seg), sr / 16000), np.arange(len(seg)), seg).astype(np.float32)
        hyp = " ".join(s.text for s in m.transcribe(seg16, language="en", beam_size=5)[0])
        r = difflib.SequenceMatcher(None, norm(line), norm(hyp)).ratio()
        if r < thr:
            bad.append((sc, i, round(r, 3), line, hyp.strip()))
            print(f"LOW {sc}:{i} {r:.3f}\n  script: {line}\n  heard : {hyp.strip()}", flush=True)
print(f"checked {len(scenes)} scenes; {len(bad)} lines under {thr}")
(ROOT / "build" / "qa_tts.json").write_text(json.dumps(bad, indent=1))
