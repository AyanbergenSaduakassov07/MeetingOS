# Saidkeep: implementation log

## 2026-12-14: P0 slice (branch `agent/saidkeep`)

### Changed

| Area | Files |
|---|---|
| Tokens, fonts | `web/src/index.css`, `web/index.html` |
| Logo | `web/src/brand/Logo.tsx`, `web/public/favicon.svg`, `docs/brand/*.svg`, `docs/assets/saidkeep-banner.svg` |
| Shell | `web/src/components/Sidebar.tsx` (groups, Create new, search row), `CommandPalette.tsx` (group labels) |
| Overview | `web/src/routes/Dashboard.tsx`, `StatCard.tsx`, `QualityIndicator.tsx` |
| Meeting record | `web/src/components/ItemCard.tsx` (one status, Evidence details), `PlayerBar.tsx` (waveform colours) |
| Registers | `web/src/routes/Register.tsx` (sentence-case headers) |
| Copy | `web/src/i18n/locales/{en,ru,kk}/translation.json`: product name, nav, evidence wording, `followups.kinds.poruchenie` |
| Tests | `web/tests/test_dashboard.py`, `test_meeting_report.py` open Evidence details before reading scores; heading "Actions & commitments" |
| Docs | `README.md` hero + rename note, the five `docs/SAIDKEEP_*.md` files, `docs/brand/screens/after-*.png` |

### Kept on purpose

`MEETINGOS_*` env vars, `meetingos:*` storage keys, `meetingos.db`, API paths, Python packages, MCP server name `meetingos`, repository name. No route paths changed, so no redirects were added.

### Test report

Run against a scratch data dir (seeded demo meetings, never `data/meetingos.db`):

| Check | Result |
|---|---|
| `tsc --noEmit` | pass |
| Biome (`web/src`, 74 files) | pass |
| `web/tests/test_copilot.py` | pass |
| `web/tests/test_dashboard.py` | pass |
| `web/tests/test_live_capture.py` | pass |
| `web/tests/test_meeting_report.py` | pass |
| `web/tests/test_meetings_list.py` | pass |
| `web/tests/test_my_work.py` | pass |
| `web/tests/test_privacy.py` | pass |
| Backend pytest | not run: no backend files changed |

The web tests are plain Playwright scripts (`python web/tests/test_x.py`), not pytest modules; most hard-code `http://127.0.0.1:5173`.

### Found while testing (not fixed here)

- After the full web e2e run, the scratch API hit `QueuePool limit of size 5 overflow 10 reached` and meeting detail returned 500 after 30 s, until restart. Something holds DB sessions open (suspect: long-lived live-session or streaming requests). Needs its own diagnosis.
- `DELETE /api/meetings/{id}` returns 501 by design, so demo data cannot be cleaned through the API.

### Screenshots

`docs/brand/screens/after-*.png` (1440 px and 390 px). Before-shots stay out of the repo: the old demo set included a recording that must not appear in public material.
