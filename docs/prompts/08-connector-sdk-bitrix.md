# 08 · Connector SDK, Bitrix24 connector, webhooks and public API (X13 X1 X15)

**Goal:** one connector interface, the first real connector (Bitrix24), and outbound webhooks.

**SDK** (`backend/connectors/base.py`): `push_task(record)`, `sync_status() -> list[StatusChange]`, `post_minutes(artifact)`, `fetch_context(entity)`, `health()`. An `external_links` table (record ↔ system, external id, direction, last_sync, error). A per-org connector config, with secrets encrypted at rest.

**Bitrix24** (REST via incoming webhook or OAuth app; must work on the on-prem "коробка", so don't rely on `ai.engine.register`):
- поручение → `tasks.task.add` with quote, link, deadline and responsible user (map users by email).
- Status sync back (poll + event handler) writes `record_events`.
- Approved minutes posted to a group chat through a bot; meetings from the Bitrix calendar can create MeetingOS meetings.
- Docs: https://apidocs.bitrix24.com (verify each method before use).

**Webhooks/API:** signed outbound webhooks (`record.created`, `record.status_changed`, `minutes.approved`); OpenAPI published at `/api/docs` behind auth.

**Accept:** a contract-test suite against a recorded Bitrix fixture (no live calls in CI); idempotent push (no duplicate tasks on retry); retry with backoff; a connector settings page.
