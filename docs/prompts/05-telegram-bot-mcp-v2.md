# 05 · Telegram bot + MCP v2 (X2 X14)

**Goal:** a daily habit in the messenger people already use, and an agent API over the ledger.

**Telegram (aiogram, webhook or long-poll, token via env):**
- Link account by one-time code from the web app.
- `/my` lists my open поручения with due dates; inline buttons: Done, Extend (asks a new date and reason), Blocked.
- Push: new поручение assigned to me (with quote), T-2d, due today, overdue.
- `/ask <question>`: org Q&A with citation links.
- Voice note → transcribed → attached as a status comment.
- Every action writes `record_events` with the actor.

**MCP v2** (`backend/mcp_server/tools.py`): add `list_records`, `get_record`, `update_record_status` (requires a token scope), `counterparty_history`, `prepare_brief`. Per-user tokens from prompt 03; scopes `read`, `write`.

**Accept:** bot handlers unit-tested with a fake Telegram API; MCP tool tests; no bot token in repo; Aitu noted as `shortcut:` for later.
