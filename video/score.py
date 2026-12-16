"""Lay the music under a rendered video (Kamil 2026-12-16: Lyria music, mixed like voice_trials/mix_01).

Spec music/score.json: {"sections": [{"from": <first scene of the section>, "beds": [<music/*.mp3 stems>]}, ...]}.
Each section's beds play in turn (4 s equal-power crossfades, looping if the section is longer); sections crossfade
over 3 s at their boundary; the last section is aligned so its bed ends with the video (natural ending).
Mix (the mix_01 recipe): narration at -18.6 LUFS, beds at -14.3 LUFS then -6 dB, ducked by the narration
(sidechaincompress threshold 0.03, ratio 8, attack 40 ms, release 600 ms), summed, then -16 LUFS / -1.5 dBTP.
Run: python3 score.py out/<video>.mp4   ->  out/<video>_music.mp4  (video stream copied; chapters kept)
     python3 score.py --audio-only       ->  out/soundtrack_preview.mp3 (narration + music, no picture needed)
"""
import json, re, subprocess, sys
from fractions import Fraction
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
SR, XF, SXF = 48000, 4.0, 3.0
VOICE_LUFS, BED_LUFS, BED_GAIN_DB, TARGET_LUFS = -18.6, -14.3, -6.0, -16.0


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def lufs(path_or_args):
    args = path_or_args if isinstance(path_or_args, list) else ["-i", str(path_or_args)]
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


def scenes():
    return [l.split()[0] for l in (ROOT / "scenes.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]


def narration_only():
    """No picture yet: lay the narration end to end (silent title cards 2.5 s) and return (wav path, starts, total)."""
    starts, parts, t = {}, [], 0.0
    for sc in scenes():
        starts[sc] = t
        if sc.startswith("act"):
            a = np.zeros(int(2.5 * 24000), np.float32)
        else:
            a = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", str(ROOT / "build/audio" / f"{sc}.wav"), "-f", "f32le",
                                   "-ac", "1", "-ar", "24000", "-"]).stdout, dtype="<f4")
        parts.append(a); t += len(a) / 24000
    wav = ROOT / "build" / "narration_only.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", "24000", "-ac", "1", "-i", "-", str(wav)],
        input=np.concatenate(parts).astype("<f4").tobytes())
    return wav, starts, t


def scene_starts():
    starts, t = {}, 0.0
    for sc in scenes():
        s = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                            "stream=r_frame_rate,nb_read_packets", "-of", "json", str(ROOT / "build/clips" / f"{sc}.mp4")]).stdout)["streams"][0]
        starts[sc] = t
        t += int(s["nb_read_packets"]) / float(Fraction(s["r_frame_rate"]))
    return starts, t


def bed(stem):
    p = ROOT / "music" / f"{stem}.mp3"
    a = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]).stdout,
                      dtype="<f4").reshape(-1, 2).copy()
    a *= 10 ** ((BED_LUFS - lufs(p)) / 20)
    nz = np.flatnonzero(np.abs(a).max(1) > 1e-3)          # trim silence at both ends
    return a[nz[0]: nz[-1] + 1]


def xfade(a, b, sec):
    n = min(int(sec * SR), len(a), len(b))
    t = np.linspace(0, np.pi / 2, n)[:, None]
    return np.concatenate([a[:-n], a[-n:] * np.cos(t) + b[:n] * np.sin(t), b[n:]])


def fade(a, sec_in, sec_out):
    a = a.copy()
    for n, sl, ramp in ((int(sec_in * SR), slice(None, None), lambda n: np.linspace(0, 1, n)),
                        (int(sec_out * SR), None, lambda n: np.linspace(1, 0, n))):
        n = min(n, len(a))
        if n:
            if sl is not None:
                a[:n] *= ramp(n)[:, None]
            else:
                a[-n:] *= ramp(n)[:, None]
    return a


def main(video):
    spec = json.loads((ROOT / "music" / "score.json").read_text())
    audio_only = video == "--audio-only"
    if audio_only:
        video, starts, total = narration_only()
    else:
        video = Path(video)
        starts, total = scene_starts()
    secs = spec["sections"]
    track = np.zeros((int((total + 1) * SR), 2), np.float32)
    for i, s in enumerate(secs):
        t0 = starts[s["from"]]
        t1 = starts[secs[i + 1]["from"]] if i + 1 < len(secs) else total
        last = i + 1 == len(secs)
        need = (t1 - t0) + (0 if last else SXF)
        beds = [bed(b) for b in s["beds"]]
        if last and len(beds[-1]) / SR >= need:              # end the film on the piece's own ending
            m = fade(beds[-1][-int(need * SR):], 2.0, 0.5)
        else:
            m, k = beds[0], 1
            while len(m) / SR < need:
                m = xfade(m, beds[k % len(beds)], XF); k += 1
            m = fade(m[: int(need * SR)], 1.5 if i else 2.5, SXF if not last else 4.0)
        a = int(t0 * SR)
        track[a: a + len(m)] += m[: len(track) - a]
    mus = ROOT / "build" / "music_track.f32"
    track.astype("<f4").tofile(mus)
    gv = VOICE_LUFS - lufs(video)
    graph = (f"[0:a]volume={gv:.2f}dB,aresample={SR},pan=stereo|c0=c0|c1=c0,asplit=2[v][sc];"
             f"[1:a]volume={BED_GAIN_DB}dB[mu];[mu][sc]sidechaincompress=threshold=0.03:ratio=8:attack=40:release=600[duck];"
             f"[duck][v]amix=inputs=2:duration=first:normalize=0[o]")
    mix = ROOT / "build" / "music_mix.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(mus),
         "-filter_complex", graph, "-map", "[o]", "-c:a", "pcm_f32le", str(mix)])
    g = TARGET_LUFS - lufs(mix)
    if audio_only:
        out = ROOT / "out" / "soundtrack_preview.mp3"
        out.parent.mkdir(exist_ok=True)
        run(["ffmpeg", "-y", "-v", "error", "-i", str(mix), "-af",
             f"volume={g:.2f}dB,alimiter=limit={10 ** (-1.5 / 20):.4f}:level=disabled", "-b:a", "192k", str(out)])
        return print(f"wrote {out}  ({total / 60:.1f} min)")
    out = video.with_name(video.stem + "_music.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(mix), "-map", "0:v:0", "-map", "1:a:0",
         "-map_metadata", "0", "-map_chapters", "0", "-c:v", "copy",
         "-af", f"volume={g:.2f}dB,alimiter=limit={10 ** (-1.5 / 20):.4f}:level=disabled",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    print(f"wrote {out}  (voice gain {gv:+.1f} dB, final gain {g:+.1f} dB, {total / 60:.1f} min)")


if __name__ == "__main__":
    main(sys.argv[1])
