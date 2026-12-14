# 02 · Ledger core: typed records, commitment ledger, decision register (M1 M2 M3 M9)

**Goal:** turn extracted items into a ledger: one record per поручение/commitment/decision/risk/concession/condition/assumption/open question, with owner, counterparty, due date, status, history and quote.

**Context:** `Evidence`, `EvidenceCitation`, `DecisionEvent` and status enums in `backend/database/models.py`; migrations are hand-written in `backend/database/migrations.py` (`_ensure_column` pattern); services in `backend/meetings/commitments.py`, `timeline.py`; routes `backend/routes/commitments.py`, `decisions.py`; UI `Commitments.tsx`, `DecisionRecord.tsx`, `Register.tsx`. Strategy §5.2.

**Do:**
1. Extend the record kind enum with `poruchenie`, `concession`, `condition`, `assumption`, `open_question`. Add `owner_id`, `counterparty`, `due_at`, `status`, `priority` where missing. Migrate existing rows.
2. Generalise status history: a `record_events` table (or widen `DecisionEvent`) with actor, from→to status, reason, source segment. Decisions keep supersession chains; add `dissent` (особое мнение) entries with speaker.
3. Store the quote in the source language plus an optional reader-language rendering flagged `is_translation` (M9).
4. Service API: `list_records(org, filters)`, `update_status(record, status, actor, reason)`, `supersede(old, new)`. Routes call services only.
5. Extraction prompt updated for the new kinds; add eval cases (RU поручение with deadline, KK decision with dissent, EN concession).

**Accept:** migration runs on `data/demo` copy and a v0.2 DB; unit tests for status transitions and supersession; eval-ci green; Commitments/Register pages show the new kinds with filters; strings in en/ru/kk.
