# Narration for the re-cut decode chassis video (2026-12-17)

107 WAV files, one per line, named by line id (`s01_c00.wav` ... `s20_c04.wav`): 24 kHz, 16-bit, mono,
leading/trailing silence trimmed. 18.3 min of speech, 147 words per minute. Per-line durations: `durations.json`.

- Voice: Google Gemini 3.8 Flash TTS, voice Iapetus, through OpenRouter (same setup as the memory-video narration),
  same style instruction for every line. Made by `../external_tts.py ../external_narration_lines.jsonl .`
- Script: `../external_narration_lines.jsonl`, the 107 lines from Kamil's 2026-12-17 email, verbatim.
- Pronunciation: Kamil's guide (Qwen3 as "chwen three", Maia as "MY-uh", MI355X, SGLang, TensorRT-LLM, PCIe, GB300,
  HGX spelled out), then the same spelled-out table as the other narration (`tts.spoken`).
- Pace: Gemini read at 136 words per minute; every file was sped up by 8 % (ffmpeg atempo 1.08, pitch kept) to reach
  the 140-160 target.
- Check: every line transcribed locally (faster-whisper small) and compared with the script (`../tools_qa_lines.py`).
  Remaining flags are transcription artefacts, not misreadings: s05_c00 heard "produce the" for "produced the",
  s08_c01 "B364" for "B three hundred's sixty-four", s13_c02 "Torai" for "tori". Four lines were re-taken once.
