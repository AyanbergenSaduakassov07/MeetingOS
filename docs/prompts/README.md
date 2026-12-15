# Build prompts (open work only)

One prompt = one worktree = one PR. Paste a prompt into Claude Code or Codex as-is.
Feature IDs (C1, M1, A1…) refer to [../strategy/PRODUCT-STRATEGY-2027.md](../strategy/PRODUCT-STRATEGY-2027.md) §3.
Prompts 01-09 and 13 are built and merged; their text lives in git history. Order and dependencies: [../ROADMAP.md](../ROADMAP.md) § "2027 roadmap".

## Rules every prompt inherits

1. Read `.claude/handoff.md` if present. Run `git worktree list` and `git branch --list 'agent/*'` first; work in `git worktree add ../Saidkeep-<slug> -b agent/<slug>`.
2. Read only what you touch: find symbols first (grep/LSP), then Read with offset/limit. `docs/strategy/PRODUCT-STRATEGY-2027.md`: read only the § the prompt names.
3. Test first for any non-trivial logic (pytest in `backend/tests`, Playwright in `web/`). `just check` must pass. AI-quality changes add a frozen case in `backend/eval` and must pass `just eval-ci`.
4. House rules: parameterised SQL only; no secrets in code; `logging` not `print`; DB access through the service layer (`backend/meetings/*`), never from route handlers; every query org-scoped; UI strings in all three locales (`web/src/i18n/locales/{en,ru,kk}`); Biome clean.
5. Never use the real database (`data/saidkeep.db`, or `data/meetingos.db` on older installs); demo data lives in `data/demo`. Temp files go to the scratchpad, not the repo.
6. Every AI-generated artifact carries the AI label and approval state (P6) once that exists.
7. Smallest complete change. A known limit gets `# shortcut: <limit>, <when to upgrade>`.
8. Finish with: what changed, how it was verified (commands + results), what was skipped. Do not commit to `main`; the integrator merges `agent/*`.

## Index

| # | Prompt | Features | Phase | Depends on | Status |
|---|---|---|---|---|---|
| 06 | [live-voice-kk](06-live-voice-kk.md) | C2 C3 C4 U3 | P1 | — | partly built: bilingual live captions, read-aloud. Open: Kazakh server TTS (provider decision) |
| 10 | [secretariat-loop](10-secretariat-loop.md) | A1 G2 G3 G4 I5 I7 G8 | P2 | 04 05 08 | partly built: protocol templates, vague gate, chaser (Telegram only), agenda, execution report, weekly digest, agent_runs. Open: email/Bitrix chaser channels, semi-annual PDF |
| 11 | [negotiation-room](11-negotiation-room.md) | A4 M4 M5 I3 G1 | P2 | 02 06 | partly built: entities, aliases, merge, dossier, brief. Open: negotiation mode in LiveHost, guest confirm, follow-up agent, UI |
| 12 | [onprem-router-redaction](12-onprem-router-redaction.md) | P3 P4 P7 P8 P11 | P2 | 03 | partly built: model policy router (local_only enforced), Whisper guard. Open: default name redaction (helpers unwired), Postgres, queue, onprem compose, admin console |
| 14 | [kk-asr-eval](14-kk-asr-eval.md) | C5 C6 | P2 | — | partly built: glossary in live ASR, KK postprocess, CER. Open: model comparison (needs downloads) |
| 15 | [mobile-consent](15-mobile-consent.md) | C10 C12 C16 U2 | P2 | 02 | partly built: consent notices + log, off-the-record gaps. Open: PWA, OCR, chair mode, live voice command |
| 16 | [global-capture](16-global-capture.md) | C7 C8 C9 C13 X10 | P3 | 08 | not started |
| 17 | [documentolog-1c](17-documentolog-1c.md) | X4 X5 | P3 | 08 09 | parked: public Documentolog API differs from the prompt; see [../integrations-documentolog-1c.md](../integrations-documentolog-1c.md) |
| 18 | [enterprise-security](18-enterprise-security.md) | X16 P5 P9 P10 P13 M12 | P3 | 03 12 | not started |
| 19 | [board-bank-modules](19-board-bank-modules.md) | A2 A3 A8 G7 I13 | P3 | 10 13 | not started |
| 20 | [claims-contradictions](20-claims-contradictions.md) | A5 I2 I4 I6 | P3 | 11 13 | not started |
| 21 | [ic-memory](21-ic-memory.md) | A6 A9 A10 | P4 | 11 20 | not started |
| 22 | [negotiation-coach](22-negotiation-coach.md) | I10 U7 | P4 | 11 | not started |
| 23 | [field-hse](23-field-hse.md) | C14 A7 | P4 | 15 | not started |
| 24 | [language-packs](24-language-packs.md) | C15 | P4 | 14 | not started |
| 25 | [decision-os-reconciliation](25-decision-os-reconciliation.md) | I11 I12 X9 X11 A11 | P5 | 17 | not started |
