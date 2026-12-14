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

### Kept on purpose (superseded by the full rename below)

At P0 the technical identifiers kept the MeetingOS name. No route paths changed, so no redirects were added.

### Test report

Run against a scratch data dir (seeded demo meetings, never the real `data/saidkeep.db` / `data/meetingos.db`):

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

## 2026-12-14: final logo and full rename

### Logo

The final mark: two Forest ribbons fold into an S around a speech bubble holding a closing quote. Wordmark `saidkeep.` in Inter 700 with a Leaf (#A4C639) dot. Vector paths were redrawn from the approved reference; one path set feeds `web/src/brand/Logo.tsx` and every file in `docs/brand/`:

| File | Use |
|---|---|
| `saidkeep-symbol.svg`, `-on-dark.svg`, `-mono.svg` | Bare mark |
| `saidkeep-icon.svg`, `-icon-light.svg`, `-icon-evergreen.svg` | App icons (Forest, Porcelain, Evergreen tiles) |
| `saidkeep-lockup.svg`, `-lockup-on-dark.svg` | Mark + wordmark (live Inter text: outline before print) |
| `web/public/favicon.svg` | Forest app icon |

The P0 "kept quote" tile and the old `docs/assets/banner.svg` are gone.

### Rename

Every `MeetingOS` / `meetingos` / `MEETINGOS_` identifier became `Saidkeep` / `saidkeep` / `SAIDKEEP_`: env vars, `saidkeep.db`, storage keys, session cookie, Python and npm package names, MCP server name, Docker service and user, launch-film composition (`SaidkeepLaunch`), GitHub repository.

Backward compatibility (tested in `backend/tests/test_rename_compat.py`):

| Old | How it keeps working |
|---|---|
| `MEETINGOS_*` env vars | `backend/__init__.py` mirrors each into `SAIDKEEP_*` when the new one is unset |
| `meetingos.db` | `config.get_db_path()` uses it while no `saidkeep.db` exists |
| `meetingos_session` cookie | still accepted (signing context unchanged) |
| `meetingos:*` localStorage | `web/src/lib/legacyStorage.ts` copies to `saidkeep:*` once at boot |
| `meetingos-data` Docker volume | volume name kept in `docker-compose.yml` |
| `~/meetingos-asr-data` | used by the ASR eval and FLEURS fetcher when it exists |

Local folders were renamed the same day: `~/Desktop/Projects/MeetingOS` is now `~/Desktop/Projects/Saidkeep`, worktrees `../Saidkeep-<task>`; the old paths remain as symlinks. Historical CHANGELOG entries keep the old name. MCP clients registered as `meetingos` need `claude mcp add ... saidkeep ...` again.

### Test report

| Check | Result |
|---|---|
| Backend pytest | 497 passed (5 compat tests + legacy-cookie logout) |
| Ruff check + format | pass |
| `tsc --noEmit`, Biome (75 files) | pass |
| Web e2e scripts (7), against an existing `meetingos.db` | pass |

### Codex review (2026-12-14), fixed

- `.env` is loaded after `import backend`, so legacy keys in `.env` were missed: `mirror_legacy_env()` now runs again after each `load_dotenv`.
- Logout now expires both `saidkeep_session` and `meetingos_session`.
- `marketing-video/scripts/capture.py` and the two web tests fall back to `MEETINGOS_API_KEY` / `MEETINGOS_TEST_URL`.
- Docker: README uses `--remove-orphans` so the old `meetingos` container stops; the volume depends on the checkout folder name, so keep it or pass `-p`.
- Not fixed: `.mcp.json` reads only `SAIDKEEP_API_KEY` (no fallback syntax); set the new name.
