# Decode chassis video

Animated, narrated video of the project's story (Kamil, 13 Dec 2026). Plan: `storyboard.md`.

- `narration/<scene>.txt` — one narration sentence (cue) per line; `tts.py` (Kokoro-82M, voice af_heart, local) writes
  `build/audio/<scene>.wav` and `.json` (cue start times, duration). Run `.venv/bin/python tts.py [scenes]`.
- `scenes/<scene>.html` — one page per scene at 1920×1080; loads `../lib/video.css` and `../lib/anim.js` and defines
  `window.build(tl)`. Nothing plays by itself: the renderer seeks every frame. Example: `scenes/s03.html`.
- `render.py` — `python3 render.py --still <scene> <t>` (one frame → build/still_*.png), `python3 render.py <scenes>`
  (clips in build/clips), `python3 render.py` (all scenes in `scenes.txt`, then join → out/decode_chassis_video.mp4),
  `--draft` for 960×540 at 15 fps.

## anim.js API (window.tl inside build)
Times are seconds or cue strings: `'c3'` = start of narration line 3 (0-based), `'c3+0.5'`, `'c3-0.2'`.
- `tl.add(sel, {preset|kf, at, dur, ease, stagger})` — presets: fadeIn, fadeOut, fadeUp, fadeDown, fadeLeft, fadeRight,
  pop, scaleIn, wipeRight, wipeLeft, wipeDown, wipeUp, growY (needs transform-origin bottom: class origin-bottom),
  growX (class origin-left), pulse, blurIn, dim. ease: out (default), inout, back, lin. Elements hold their first
  keyframe before `at` (fill both), so anything animated in is invisible until its time.
- `tl.draw(sel, {at, dur, stagger})` — draw SVG strokes (path/line/polyline/circle).
- `tl.count(sel, {from, to, at, dur, dec, pre, post})` — count a number (or data-to / data-dec / data-pre / data-post).
- `tl.type(sel, {at, dur})` — type text in.
- `tl.fn(at, dur, (p, t) => …)` — any per-frame update (p clamped 0–1); use for moving packets, morphs, bar heights.
- `tl.T('c2+0.4')` — resolve a time.
Rules: deterministic only (no Math.random without a seed, no setTimeout/rAF animation, no CSS animations/transitions —
everything through tl so seeking works). Fonts come from Google Fonts (network needed when rendering).


Voice and music (Kamil 2026-12-16): narration re-voiced with Google Gemini 3.8 Flash TTS, voice Iapetus, via
OpenRouter (`tts.py`, default engine `gemini`); `build/audio/` holds the narration, `build/audio_ref/` the Kokoro cues
the scenes were timed against. Lyria 4 music beds in `music/`; after a full render run
`python3 score.py out/decode_chassis_video.mp4` for `out/decode_chassis_video_music.mp4` (sections in `music/score.json`).
