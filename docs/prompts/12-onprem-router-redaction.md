# 12 · On-prem appliance, Postgres, model router, default redaction, admin console (P3 P4 P7 P8 P11)

**Goal:** one install runs fully offline on customer hardware; cloud models are a policy choice, never a default leak.

**Do:**
1. Postgres + pgvector support behind the existing SQLAlchemy models and `backend/memory/backends` (keep SQLite + sqlite-vec for single-box). CI runs tests on both.
2. Job queue (arq/Redis when configured, in-process otherwise) for ASR, extraction and agents; no DB write transaction across LLM awaits (memory note).
3. Model router: per task (`live_asr`, `final_asr`, `diarize`, `extract`, `verify`, `answer`, `translate`, `tts`, `embed`) an org policy `local_only | cloud_allowed | cloud_preferred` plus a model id; logged in `ProviderCall` with egress flags (`egress_log.py`).
4. Redaction on by default before any cloud call, including person names (extend `redaction.py` / `redaction_rules.py`); reversible placeholders.
5. Compose profile `onprem`: api, web, postgres, minio, redis, vllm/ollama, keycloak (optional); an air-gap bundle script that pre-pulls images and model weights with checksums.
6. Admin console: models/policy, retention, connectors, usage, approvals queue.

**Accept:** a test proves `local_only` blocks every cloud provider; a redaction test covers KK/RU/EN names; `docker compose --profile onprem up` documented in RUNNING.md and smoke-tested.
