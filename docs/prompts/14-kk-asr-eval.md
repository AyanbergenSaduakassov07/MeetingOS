# 14 · Kazakh ASR quality and code-switching evaluation (C5 C6)

**Goal:** a published, honest WER for KK, RU and KK↔RU code-switching, and a better KK model.

**Do:**
1. An eval set: FLEURS kk/ru plus ISSAI KSC samples plus 20 self-recorded consented code-switch utterances; store references in `backend/eval` (audio outside git if large; manifest with checksums).
2. `just eval-asr` reports WER/CER per language and on code-switching, per model.
3. Compare `large-v3-turbo`, `large-v3`, and available KK fine-tunes (e.g. on Hugging Face; check licences); add punctuation restoration for KK.
4. Domain hotwords from the org glossary (prompt 13) passed as an initial prompt.

**Accept:** a results table in `docs/research/asr-eval-<date>.md`; the default switches only if WER improves without RU regression. Use AMI + FLEURS kk/ru only for anything public (memory note).
