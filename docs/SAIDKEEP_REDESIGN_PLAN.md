# Saidkeep: redesign plan

One vertical slice per step, each shippable on its own. Routes keep their paths; no redirects needed yet because no route was renamed.

## P0: brand and shell (this branch, `agent/saidkeep`)

- [x] Tokens: Evergreen & Porcelain, Inter + IBM Plex Mono, status tints, motion tokens
- [x] Final logo (S-ribbon speech bubble), app icons, favicon, lockups, README banner
- [x] Sidebar: Workspace / Governance / Intelligence, Create new menu, search with ⌘K
- [x] Overview: tiles first, "Add recording" primary action
- [x] Meeting record: one verification status per claim, Evidence details disclosure
- [x] Evidence wording across en/ru/kk ("evidence verification", not "accuracy")
- [x] Register table headers sentence case; missing `poruchenie` label
- [x] Visible product name Saidkeep in en/ru/kk, page title, meta description

## P1: registers and lists

- [x] Meetings list as a table: title, language, recorded, duration, decisions/actions/risks, status; sticky header; row links
- [x] Shared register toolbar: kind filter, search, status filter, count, "Clear filters"
- [x] Empty, loading and error states per the design system copy rules (`EmptyState`: title, one sentence, one action; filtered-to-zero offers "Clear filters")
- [x] Tile labels with nouns ("Approved decisions")
- [x] Mobile shell: labelled menu button, sticky page header (phone header bar above the scroller)

## P2: record depth

- [x] Inspector panel on the meeting page (evidence, approval history, linked records) instead of inline details
- [x] Approval trail on decisions (who approved, when, which version)
- [x] Dark theme from the same tokens (System / Light / Dark in Settings → Language, sidebar quick toggle)

## P3: administration

- [ ] Settings grouped under Administration (privacy, providers, people) once people/roles exist in the backend (still blocked 2026-12-15: `UserRole` is in the model, but there is no API to list people or assign roles)
- [x] Self-hosted fonts for on-premise installs (`web/src/fonts.css`, `web/public/fonts/`)

## Rules for every step

- Every visible control works; no placeholder pages.
- Strings in en/ru/kk; Biome and `tsc` clean; web e2e scripts pass.
- Legacy `MEETINGOS_*` env vars, `meetingos.db`, `meetingos:*` keys and the `meetingos_session` cookie keep working (see `backend/tests/test_rename_compat.py`).
