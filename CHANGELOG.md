# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow [SemVer](https://semver.org/).

## [Unreleased]

### Added
- Live multilingual captions: guest links, QR code, presenter view, translated history for late joiners, 18 languages.
- Redesigned app shell: labelled sidebar, ⌘K palette, New menu, IBM Plex light theme.
- Home briefing (needs attention, extraction quality, register counters), decisions and risks registers, follow-ups register, person records, prep brief screen.
- Meeting record as one scroll with a transcript / ask side pane and waveform player.
- Kazakh interface locale alongside English and Russian.
- `openai_compatible` provider for OpenRouter, vLLM, Ollama and LM Studio.
- `npm run dev | demo | demo:reset`; the demo opens with three recorded meetings.
- Loading skeletons, offline banner, shared error notice with retry.

### Fixed
- Accessibility (axe AA): underlined inline links, 24 px link targets, select focus rings.
- Every dashboard counter is a working drill-down.
- Demo audio resolves when the data directory is nested under `data/`.

## [0.2.0] - 2026-11-10

### Added
- API key auth, recording consent, egress allowlist with a logged Privacy page, redaction, retention purge.
- MCP server with read-only `list_meetings`, `list_commitments` and `ask`.
- Docker image and compose file.
- Playwright suites in CI against a seeded dataset.
- Evidence-first extraction with a quote verifier, commitments tracker, org copilot with citations, decision timeline, board mode, documents library.

[Unreleased]: https://github.com/AyanbergenSaduakassov07/MeetingOS/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/AyanbergenSaduakassov07/MeetingOS/releases/tag/v0.2.0
