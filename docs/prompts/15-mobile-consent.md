# 15 · Mobile PWA capture, document ingest, consent engine, chair mode (C10 C12 C16 U2)

**Do:**
1. PWA manifest + service worker: record in the room, offline queue in IndexedDB, resumable upload.
2. Document ingest with OCR (KK/RU/EN) for scans; contracts/term sheets/board packs become linked sources (extend `backend/meetings/documents.py`).
3. Consent engine: per-jurisdiction notice text, participant consent log, voice command "не записывать / off the record" pauses capture and marks the gap in the transcript.
4. Chair mode: a live list of detected decisions and поручения with "confirm owner/deadline" before closing the meeting.

**Accept:** an offline upload test (Playwright with network offline); the off-the-record gap is visible and excluded from extraction; en/ru/kk.
