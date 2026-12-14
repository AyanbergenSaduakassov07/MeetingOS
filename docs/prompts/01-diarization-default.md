# 01 · Speaker diarization on by default (C1)

**Goal:** every meeting has speakers, so commitments get owners. Today every real meeting shows 0 speakers (ROADMAP v0.3).

**Context:** transcription providers in `backend/transcription/providers/`; `Speaker` and `TranscriptSegment` in `backend/database/models.py`; pipeline in `backend/run_pipeline.py` / `backend/meetings/ingestion.py`; UI says "not separated" today (`MeetingDetail.tsx`).

**Do:**
1. Add a `Diarizer` behind an interface with a local backend (pyannote 3.x; HF token via env, documented in `.env.example`) and a no-op fallback that keeps today's behaviour.
2. Assign segments to speakers by overlap; persist `Speaker` rows; expose `DIARIZATION_PROVIDER` in `backend/config.py`.
3. Map speakers to names: calendar/meeting attendees if present, otherwise "Speaker 1…n", editable in the UI (rename propagates to owners of records).
4. Extraction prompt receives speaker labels so `owner` is filled.

**Accept:** test with a two-voice fixture (`write_tone_wav` or a short FLEURS clip) gives 2 speakers; extraction on a seeded meeting fills owners; `just check` green; fallback path unchanged when the provider is off.
**Skip:** voice enrollment (later), overlap-speech handling.
