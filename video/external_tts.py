"""Per-line narration for the re-cut decode chassis video (Kamil 2026-12-17: his other PC cannot reach cloud voices).

Same setup as the memory video and tts.py: Google Gemini 3.8 Flash TTS, voice Iapetus, through OpenRouter's
/audio/speech, the same style instruction. Input: lines.jsonl (one object per line: {"id": "s01_c00", "text": ...,
optional "say": spelled-out form}). Output: one WAV per line, named by its id, 24 kHz 16-bit mono, leading and
trailing silence trimmed. Pronunciation: Kamil's guide (EXTRA, from the 2026-12-17 email) then tts.spoken(), the same
spelled-out table the other narration used. Re-takes: --take <id>=<n>. QA: tools_qa_lines.py.
Run: .venv/bin/python external_tts.py lines.jsonl <out_dir> [--take s20_c03=1 ...]
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
import tts                                      # gemini_line, GM_* settings, SR (24 kHz), trimming, cache

EXTRA = [(r"\bQwen3\b", "Chwen three"), (r"\bQwen\b", "Chwen"), (r"\bMaia\b", "Maya"), (r"\bSGLang\b", "S G Lang"),
         (r"\bTensorRT-LLM\b", "Tensor R T, L L M"), (r"\bMI355X\b", "M I three fifty-five X"), (r"\bPCIe\b", "P C I express"),
         (r"\bGB300\b", "G B three hundred"), (r"\bHGX\b", "H G X"), (r"\bAMD\b", "A M D"), (r"\bSLC\b", "S L C")]


def say(text):
    for pat, rep in EXTRA:
        text = re.sub(pat, rep, text)
    return tts.spoken(text)


def main(argv):
    src, out = Path(argv[0]), Path(argv[1])
    takes = dict(a.split("=") for a in argv[2:] if "=" in a)
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in src.read_text().splitlines() if l.strip()]
    def one(r):
        text = say(r["text"])
        a = tts.gemini_line(text, int(takes.get(r["id"], 0)))
        sf.write(out / f"{r['id']}.wav", a, tts.SR, subtype="PCM_16")
        return r["id"], len(a) / tts.SR, len(r["text"].split())
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, rows))
    secs, words = sum(r[1] for r in res), sum(r[2] for r in res)
    print(f"{len(res)} lines, {words} words, {secs / 60:.1f} min of speech, {60 * words / secs:.0f} words per minute")
    (out / "durations.json").write_text(json.dumps({i: round(d, 3) for i, d, _ in res}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
