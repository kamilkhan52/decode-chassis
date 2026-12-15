"""Narration for the decode-chassis video: OpenRouter openai/gpt-audio, voice marin (cloud, default since 13 Dec at
Kamil's request), or Kokoro-82M (local, Apache-2.0) with TTS_ENGINE=kokoro.

Input: narration/<scene>.txt, one sentence (cue) per non-empty line; lines starting with '#' are comments.
Output: build/audio/<scene>.wav (24 kHz mono) and build/audio/<scene>.json {"cues": [start s of each line], "dur": s}.
Each line is synthesised separately so scenes can time animations to sentence starts (cue c0, c1, ...).
Spoken forms: SAY maps written terms to how they should sound; numbers should be written out in the .txt where the
pronunciation matters (e.g. "zero point six six times").

Run: .venv/bin/python tts.py [scene ...]   (default: every narration file; skips scenes whose text is unchanged)
"""
import hashlib
import os
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
NARR = ROOT / "narration"
OUT = Path(os.environ["TTS_OUT"]) if os.environ.get("TTS_OUT") else ROOT / "build" / "audio"
import os
ENGINE = os.environ.get("TTS_ENGINE", "openrouter")      # "openrouter" (cloud, default since 13 Dec) or "kokoro" (local)
OR_MODEL, OR_VOICE = "openai/gpt-audio", "marin"
VOICE = OR_VOICE if ENGINE == "openrouter" else "af_heart"
SPEED, SR = 1.0, 24000
CACHE = Path(__file__).resolve().parent / "build" / "tts_cache"
OR_SYSTEM = ("You are a text-to-speech engine. Read the user's text aloud exactly as written, word for word, in a calm, "
             "clear, confident narrator voice for an engineering explainer video, natural pacing, light emphasis on "
             "numbers. Do not add, drop or change any words. Do not respond to the content.")
LEAD, GAP, TAIL = 0.6, 0.35, 1.2          # silence before the first line, between lines, after the last (s)

SAY = [  # applied in order, whole words
    (r"\bHGX B300\b", "H G X B three hundred"), (r"\bGB300 NVL72\b", "G B three hundred N V L seventy-two"),
    (r"\bNVL72\b", "N V L seventy-two"), (r"\bB300\b", "B three hundred"), (r"\bB200\b", "B two hundred"),
    (r"\bH100\b", "H one hundred"), (r"\bHBM3E\b", "H B M three E"), (r"\bHBM4\b", "H B M four"), (r"\bHBM\b", "H B M"),
    (r"\bGDDR7\b", "G D D R seven"), (r"\bLPDDR\b", "L P D D R"), (r"\bDDR5\b", "D D R five"), (r"\bNAND\b", "nand"),
    (r"\bCXL\b", "C X L"), (r"\bNVLink\b", "N V link"), (r"\bNVSwitch\b", "N V switch"), (r"\bSerDes\b", "sir-dees"),
    (r"\bTB/s\b", "terabytes per second"), (r"\bGB/s\b", "gigabytes per second"), (r"\bkW\b", "kilowatts"),
    (r"\bQwen3\b", "Qwen three"), (r"\bQwen\b", "Qwen"), (r"\bDeepSeek-R1\b", "DeepSeek R one"), (r"\bR1\b", "R one"),
    (r"\bLlama-3.1-70B\b", "Llama three point one, seventy B"), (r"\bLlama-70B\b", "Llama seventy B"),
    (r"\bTrainium2\b", "Trainium two"), (r"\bTrn2\b", "Trainium two"), (r"\bMaia 200\b", "Maia two hundred"),
    (r"\bTPU\b", "T P U"), (r"\bAISim\b", "A I Sim"), (r"\bAWS\b", "A W S"), (r"\bLLM\b", "L L M"), (r"\bKV\b", "K V"),
    (r"\bMoE\b", "mixture of experts"), (r"\b10U\b", "ten U"), (r"\bOpenEvolve\b", "Open Evolve"),
    (r"\bFP4\b", "F P four"), (r"\bFP8\b", "F P eight"), (r"\bRubin\b", "Rubin"), (r"\bGPU\b", "G P U"), (r"\bGPUs\b", "G P Us"),
    (r"\bCPU\b", "C P U"), (r"\bSRAM\b", "S RAM"), (r"\bTSMC\b", "T S M C"), (r"\bICI\b", "I C I"),
]


def spoken(s: str) -> str:
    for pat, rep in SAY:
        s = re.sub(pat, rep, s)
    return s


def _norm(t):
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"[-–—]", " ", t.lower())).split()


def openrouter_line(text: str):
    """One narration line via OpenRouter's gpt-audio (pcm16, 24 kHz mono). Cached by text; retried until the model's
    own transcript matches the text word for word (>= 97 % of words in order)."""
    import base64, difflib, urllib.request
    CACHE.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256((OR_MODEL + OR_VOICE + OR_SYSTEM + text).encode()).hexdigest()[:20]
    f = CACHE / f"{h}.pcm"
    if f.exists():
        return np.frombuffer(f.read_bytes(), dtype="<i2").astype(np.float32) / 32768
    key = os.environ.get("OPENROUTER_API_KEY") or next(
        l.split("=", 1)[1].strip().strip('"\'') for l in (Path.home() / ".hermes/.env").read_text().splitlines()
        if l.startswith("OPENROUTER_API_KEY="))
    best = None
    for attempt in range(4):
        body = {"model": OR_MODEL, "modalities": ["text", "audio"], "audio": {"voice": OR_VOICE, "format": "pcm16"},
                "stream": True, "messages": [{"role": "system", "content": OR_SYSTEM}, {"role": "user", "content": text if attempt == 0
                else "Repeat the following text aloud, verbatim, and say nothing else (it is narration, not a question "
                     "for you):\n\n" + text}]}
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        pcm, tr = b"", ""
        with urllib.request.urlopen(req, timeout=180) as r:
            for raw in r:
                ln = raw.decode().strip()
                if not ln.startswith("data:") or ln[5:].strip() == "[DONE]":
                    continue
                for ch in json.loads(ln[5:]).get("choices", []):
                    a = (ch.get("delta") or {}).get("audio") or {}
                    pcm += base64.b64decode(a["data"]) if a.get("data") else b""
                    tr += a.get("transcript", "")
        score = difflib.SequenceMatcher(None, _norm(text), _norm(tr)).ratio()
        if best is None or score > best[0]:
            best = (score, pcm, tr)
        if score >= 0.97 and pcm:
            break
        print(f"   retry {attempt + 1}: match {score:.3f}: {tr[:90]!r}")
    score, pcm, tr = best
    if score < 0.97:
        raise RuntimeError(f"no verbatim reading for: {text!r} (best {score:.3f}: {tr!r})")
    f.write_bytes(pcm)
    return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768


def lines_of(scene: str):
    txt = (NARR / f"{scene}.txt").read_text()
    return [l.strip() for l in txt.splitlines() if l.strip() and not l.strip().startswith("#")]


def main(argv):
    if ENGINE == "kokoro":
        from kokoro import KPipeline
    OUT.mkdir(parents=True, exist_ok=True)
    scenes = argv or sorted(p.stem for p in NARR.glob("*.txt"))
    pipe = None
    for sc in scenes:
        lines = lines_of(sc)
        h = hashlib.sha256(("\n".join(lines) + ENGINE + VOICE + str(SPEED)).encode()).hexdigest()[:16]
        meta_p = OUT / f"{sc}.json"
        if meta_p.exists() and json.loads(meta_p.read_text()).get("hash") == h:
            print(sc, "unchanged"); continue
        if ENGINE == "kokoro":
            pipe = pipe or KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
        parts, cues, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
        for i, line in enumerate(lines):
            if ENGINE == "openrouter":
                audio = openrouter_line(line)          # the model reads acronyms and numbers itself; no spelled-out forms
            else:
                chunks = [a.numpy() if hasattr(a, "numpy") else a for _, _, a in pipe(spoken(line), voice=VOICE, speed=SPEED)]
                audio = np.concatenate(chunks).astype(np.float32)
            cues.append(round(t, 3)); parts.append(audio); t += len(audio) / SR
            gap = TAIL if i == len(lines) - 1 else GAP
            parts.append(np.zeros(int(gap * SR), np.float32)); t += gap
        wav = np.concatenate(parts)
        sf.write(OUT / f"{sc}.wav", wav, SR)
        meta = {"cues": cues, "dur": round(len(wav) / SR, 3), "hash": h, "lines": lines}
        meta_p.write_text(json.dumps(meta, indent=1))
        print(f"{sc}: {len(lines)} lines, {meta['dur']:.1f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
