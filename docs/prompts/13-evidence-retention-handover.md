# 13 · Evidence integrity, retention, legal hold, handover pack, glossary (M7 M8 M10 M11)

**Do:**
1. SHA-256 of every audio/doc object at ingest, plus a hash chain over `record_events` (each row stores prev hash); a verify endpoint and an "evidence certificate" export (hashes, timestamps, chain proof).
2. Legal hold per meeting/record/entity blocks deletion and retention.
3. Retention policies per org × record kind × jurisdiction (presets: ARDFM Res. 35 permanent for board/правление; GDPR minimisation); extend `backend/meetings/retention.py`.
4. Handover pack for a person: open commitments, decisions owned, counterparties, key quotes; reassign in one action.
5. Org glossary and aliases, used by ASR prompts, extraction and search.

**Accept:** a tamper test (edit a row → verify fails); a retention job test with a frozen clock; handover reassign writes events.
