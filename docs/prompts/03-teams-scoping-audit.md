# 03 · Users, org scoping on every route, audit log (P1 P2 M6)

**Goal:** finish v0.4 Teams. More than one person and org on one install; nobody reads another org's data.

**Context:** `backend/auth.py` (shared key + session cookie), `UserRole`, `Organization`, `User`, `Visibility` in models; memory note: per-org scoping on routes still missing.

**Do:**
1. Accounts: email + password (argon2) and magic link; roles from `UserRole`; per-user revocable API tokens for agents/MCP.
2. A single dependency `current_org_user()`; every service function takes `org_id`; add a cross-tenant pytest that walks every route with org B's token against org A's ids and expects 404.
3. Record visibility (private/team/org) enforced in services and in copilot/MCP retrieval.
4. Append-only `audit_log` (who, what, object, action: view/listen/export/approve/sign, ip, at) plus an admin page to filter it.

**Accept:** cross-tenant test covers 100% of routes (enumerated from the app router); existing shared-key mode still works for single-box; `just check` green.
