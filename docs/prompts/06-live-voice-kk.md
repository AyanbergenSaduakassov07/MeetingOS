# 06 · Live voice: server Kazakh TTS, hallucination filter, GPU, bilingual view (C2 C3 C4 U3)

**Context:** `web/src/routes/LiveViewer.tsx` `useSpeakCaptions` uses browser voices (no Kazakh on macOS/Chrome, see the `shortcut:` comment); `backend/live/asr.py`, `segmenter.py`, `session.py`.

**Do:**
1. `GET /api/live/sessions/{id}/tts?segment=&lang=` returns audio (Piper KK / ISSAI model locally; Yandex SpeechKit optional via env). Cache per segment+lang. Viewer uses server TTS when the browser has no voice for the language, queued in caption order.
2. Drop Whisper silence hallucinations: VAD gate + blocklist ("Thank you.", "Продолжение следует...", "Субтитры сделал…") only when the segment's speech probability is low; unit tests with silent audio.
3. Device selection: CUDA → MPS (if supported by the backend) → CPU; turbo model for live, large for final. Log the chosen device.
4. Bilingual side-by-side captions and a two-language presenter mode.

**Accept:** pilot script (`pilot.py` pattern) on a KK FLEURS clip plays Kazakh voice in the viewer; silence test produces no captions; en/ru/kk strings.
