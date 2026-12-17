"""QA for per-line narration WAVs: transcribe each (faster-whisper small, local) and compare with lines.jsonl.
Numbers and single letters are normalised as in tools_qa_tts.py; lines under 0.85 are listed.
Run: uv run --with faster-whisper --with numpy --with soundfile python tools_qa_lines.py lines.jsonl <wav_dir>"""
import difflib, json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
sys.argv, args = sys.argv[:1], sys.argv[1:]
import importlib.util
spec = importlib.util.spec_from_file_location("q", Path(__file__).with_name("tools_qa_tts.py"))
src = Path(spec.origin).read_text()
norm_src = src[src.index("NUM = "): src.index("m = WhisperModel")]
ns = {"re": __import__("re")}; exec(norm_src, ns); norm = ns["norm"]
m = WhisperModel("small", device="cpu", compute_type="int8")
rows = [json.loads(l) for l in Path(args[0]).read_text().splitlines() if l.strip()]
bad = 0
for r in rows:
    a, sr = sf.read(Path(args[1]) / f"{r['id']}.wav", dtype="float32")
    a16 = np.interp(np.arange(0, len(a), sr / 16000), np.arange(len(a)), a).astype(np.float32)
    hyp = " ".join(s.text for s in m.transcribe(a16, language="en", beam_size=5)[0]).strip()
    q = difflib.SequenceMatcher(None, norm(r["text"]), norm(hyp)).ratio()
    if q < 0.85:
        bad += 1; print(f"LOW {r['id']} {q:.3f}\n  script: {r['text']}\n  heard : {hyp}")
print(f"checked {len(rows)} lines; {bad} under 0.85")
