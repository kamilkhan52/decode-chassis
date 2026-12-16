"""Narration for the videos. Default since 2026-12-16 (Kamil's choice after a blind voice trial, video/voice_trials/):
Google Gemini 3.8 Flash TTS, voice Iapetus, through OpenRouter's /audio/speech (TTS_ENGINE=gemini). Older engines:
TTS_ENGINE=openrouter (openai/gpt-audio, voice marin, 13-16 Dec) and TTS_ENGINE=kokoro (local Kokoro-82M).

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
ENGINE = os.environ.get("TTS_ENGINE", "gemini")          # "gemini" (default since 16 Dec), "openrouter", "kokoro"
OR_MODEL, OR_VOICE = "openai/gpt-audio", "marin"
GM_MODEL, GM_VOICE = "google/gemini-3.8-flash-tts", "Iapetus"
GM_STYLE = ("Narrate like a calm, warm, intelligent science documentary narrator explaining engineering to a curious "
            "engineer: unhurried, clear, natural emphasis on the key numbers and contrasts, short pauses between sentences.")
VOICE = {"gemini": GM_VOICE, "openrouter": OR_VOICE}.get(ENGINE, "af_heart")
SPEED, SR = 1.0, 24000
CACHE = Path(__file__).resolve().parent / "build" / "tts_cache"
OR_SYSTEM = ("You are a text-to-speech engine. Read the user's text aloud exactly as written, word for word, in a calm, "
             "clear, confident narrator voice for an engineering explainer video, natural pacing, light emphasis on "
             "numbers. Do not add, drop or change any words. Do not respond to the content.")
LEAD, GAP, TAIL = 0.6, 0.35, 1.2          # silence before the first line, between lines, after the last (s)

SAY = [  # applied in order, whole words; memory-video terms first (longest first), decode-chassis terms after
    (r"\bLPCAMM2\b", "L P cam two"), (r"\bSOCAMM2\b", "so-cam two"), (r"\bSOCAMM\b", "so-cam"), (r"\bCAMM2\b", "cam two"),
    (r"\bLPDDR5X\b", "L P D D R five X"), (r"\bLPDDR5\b", "L P D D R five"), (r"\bLPDDR6\b", "L P D D R six"),
    (r"\bGDDR6X\b", "G D D R six X"), (r"\bGDDR6\b", "G D D R six"), (r"\bGDDR\b", "G D D R"),
    (r"\bSPHBM4\b", "S P H B M four"), (r"\bHBM4E\b", "H B M four E"), (r"\bHBM2E\b", "H B M two E"),
    (r"\bHBM2\b", "H B M two"), (r"\bHBM3\b", "H B M three"),
    (r"\bDDR4\b", "D D R four"), (r"\bDDR6\b", "D D R six"), (r"\bDDR\b", "D D R"),
    (r"\bMRDIMMs\b", "M R dims"), (r"\bMRDIMM\b", "M R dim"), (r"\bLRDIMM\b", "L R dim"), (r"\bRDIMMs\b", "R dims"),
    (r"\bRDIMM\b", "R dim"), (r"\bDIMMs\b", "dims"), (r"\bDIMM\b", "dim"),
    (r"\bDRAM\b", "D RAM"), (r"\bRCD\b", "R C D"), (r"\bCKD\b", "C K D"), (r"\bECC\b", "E C C"), (r"\bNRZ\b", "N R Z"),
    (r"\bPAM3\b", "pam three"), (r"\bPAM4\b", "pam four"), (r"\bTSVs\b", "T S Vs"), (r"\bTSV\b", "T S V"),
    (r"\bI/O\b", "I O"), (r"\b3DS\b", "three D S"), (r"\bPCI\b", "P C I"), (r"\bPCs\b", "P Cs"), (r"\bPC\b", "P C"),
    (r"\bCPUs\b", "C P Us"), (r"\bAI\b", "A I"), (r"\bJEDEC\b", "jedec"), (r"\bVDDQ\b", "V D D Q"),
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


def _or_key():
    return os.environ.get("OPENROUTER_API_KEY") or next(
        l.split("=", 1)[1].strip().strip('"\'') for l in (Path.home() / ".hermes/.env").read_text().splitlines()
        if l.startswith("OPENROUTER_API_KEY="))


def _trim(a, thr=10 ** (-48 / 20), keep=0.04):
    """Cut leading/trailing silence (below -48 dBFS) so line starts, and so cues, are exact; keep 40 ms."""
    idx = np.flatnonzero(np.abs(a) > thr)
    if not len(idx):
        return a
    k = int(keep * SR)
    return a[max(0, idx[0] - k): idx[-1] + k]


def gemini_line(text: str, take: int = 0):
    """One narration line via OpenRouter /audio/speech (Gemini TTS, pcm16). Cached by model, voice, style and text."""
    import urllib.request
    CACHE.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256((GM_MODEL + GM_VOICE + GM_STYLE + text + (f"#take{take}" if take else "")).encode()).hexdigest()[:20]
    f = CACHE / f"g_{h}.pcm"
    if not f.exists():
        body = {"model": GM_MODEL, "input": text, "voice": GM_VOICE, "instructions": GM_STYLE, "response_format": "pcm"}
        last = None
        for attempt in range(5):
            try:
                req = urllib.request.Request("https://openrouter.ai/api/v1/audio/speech", data=json.dumps(body).encode(),
                                             headers={"Authorization": "Bearer " + _or_key(), "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=300) as r:
                    ct, data = r.headers.get("Content-Type", ""), r.read()
                rate = int(next((p.split("=")[1] for p in ct.split(";") if p.strip().startswith("rate=")), SR))
                if rate != SR or len(data) < SR:          # 24 kHz expected; under 0.5 s of audio means a failed reading
                    raise RuntimeError(f"unexpected audio: {ct}, {len(data)} bytes")
                f.write_bytes(data)
                break
            except Exception as e:  # noqa: BLE001 (network errors, 5xx, rate limits)
                last = e
                import time; time.sleep(3 * (attempt + 1))
        else:
            raise RuntimeError(f"Gemini TTS failed for {text!r}: {last}")
    return _trim(np.frombuffer(f.read_bytes(), dtype="<i2").astype(np.float32) / 32768)


def take_of(scene: str, i: int) -> int:
    """Re-take number for line i of a scene (narration/takes.json, written by the QA pass when a reading was wrong)."""
    tp = NARR / "takes.json"
    return json.loads(tp.read_text()).get(f"{scene}:{i}", 0) if tp.exists() else 0


def lines_of(scene: str):
    txt = (NARR / f"{scene}.txt").read_text()
    return [l.strip() for l in txt.splitlines() if l.strip() and not l.strip().startswith("#")]


def main(argv):
    if ENGINE == "kokoro":
        from kokoro import KPipeline
    OUT.mkdir(parents=True, exist_ok=True)
    scenes = argv or sorted(p.stem for p in NARR.glob("*.txt"))
    pipe = None
    if ENGINE == "gemini":                         # fetch every line in parallel first; the loop below then reads the cache
        from concurrent.futures import ThreadPoolExecutor
        jobs = [(spoken(l), take_of(sc, i)) for sc in scenes for i, l in enumerate(lines_of(sc))]
        with ThreadPoolExecutor(int(os.environ.get("TTS_JOBS", "8"))) as ex:
            list(ex.map(lambda j: gemini_line(*j), jobs))
    for sc in scenes:
        lines = lines_of(sc)
        takes = [take_of(sc, i) for i in range(len(lines))] if ENGINE == "gemini" else []
        h = hashlib.sha256(("\n".join(lines) + ENGINE + VOICE + str(SPEED) + (GM_MODEL + GM_STYLE + str(takes) if ENGINE == "gemini" else "")).encode()).hexdigest()[:16]
        meta_p = OUT / f"{sc}.json"
        if meta_p.exists() and json.loads(meta_p.read_text()).get("hash") == h:
            print(sc, "unchanged"); continue
        if ENGINE == "kokoro":
            pipe = pipe or KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
        parts, cues, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
        for i, line in enumerate(lines):
            if ENGINE == "gemini":
                audio = gemini_line(spoken(line), takes[i])
            elif ENGINE == "openrouter":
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
