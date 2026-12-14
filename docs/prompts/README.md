# Build prompts (2027 roadmap)

One prompt = one worktree = one PR. Paste a prompt into Claude Code or Codex as-is.
Feature IDs (C1, M1, A1…) refer to [../strategy/PRODUCT-STRATEGY-2027.md](../strategy/PRODUCT-STRATEGY-2027.md) §3.
Order and dependencies: [../ROADMAP.md](../ROADMAP.md) § "2027 roadmap".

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

| # | Prompt | Features | Phase | Depends on |
|---|---|---|---|---|
| 01 | [diarization-default](01-diarization-default.md) | C1 | P1 | — |
| 02 | [ledger-core](02-ledger-core.md) | M1 M2 M3 M9 | P1 | — |
| 03 | [teams-scoping-audit](03-teams-scoping-audit.md) | P1 P2 M6 | P1 | — |
| 04 | [ai-label-approvals](04-ai-label-approvals.md) | P6 U5 G5 | P1 | 02 |
| 05 | [telegram-bot-mcp-v2](05-telegram-bot-mcp-v2.md) | X2 X14 | P1 | 02 03 |
| 06 | [live-voice-kk](06-live-voice-kk.md) | C2 C3 C4 U3 | P1 | — |
| 07 | [my-work-home](07-my-work-home.md) | U1 U4 | P1 | 02 03 |
| 08 | [connector-sdk-bitrix](08-connector-sdk-bitrix.md) | X13 X1 X15 | P2 | 02 |
| 09 | [ncalayer-signing](09-ncalayer-signing.md) | X3 | P2 | 04 |
| 10 | [secretariat-loop](10-secretariat-loop.md) | A1 G2 G3 G4 I5 I7 G8 | P2 | 04 05 08 |
| 11 | [negotiation-room](11-negotiation-room.md) | A4 M4 M5 I3 G1 | P2 | 02 06 |
| 12 | [onprem-router-redaction](12-onprem-router-redaction.md) | P3 P4 P7 P8 P11 | P2 | 03 |
| 13 | [evidence-retention-handover](13-evidence-retention-handover.md) | M7 M8 M10 M11 | P2 | 02 |
| 14 | [kk-asr-eval](14-kk-asr-eval.md) | C5 C6 | P2 | — |
| 15 | [mobile-consent](15-mobile-consent.md) | C10 C12 C16 U2 | P2 | 02 |
| 16 | [global-capture](16-global-capture.md) | C7 C8 C9 C13 X10 | P3 | 08 |
| 17 | [documentolog-1c](17-documentolog-1c.md) | X4 X5 | P3 | 08 09 |
| 18 | [enterprise-security](18-enterprise-security.md) | X16 P5 P9 P10 P13 M12 | P3 | 03 12 |
| 19 | [board-bank-modules](19-board-bank-modules.md) | A2 A3 A8 G7 I13 | P3 | 10 13 |
| 20 | [claims-contradictions](20-claims-contradictions.md) | A5 I2 I4 I6 | P3 | 11 13 |
| 21 | [ic-memory](21-ic-memory.md) | A6 A9 A10 | P4 | 11 20 |
| 22 | [negotiation-coach](22-negotiation-coach.md) | I10 U7 | P4 | 11 |
| 23 | [field-hse](23-field-hse.md) | C14 A7 | P4 | 15 |
| 24 | [language-packs](24-language-packs.md) | C15 | P4 | 14 |
| 25 | [decision-os-reconciliation](25-decision-os-reconciliation.md) | I11 I12 X9 X11 A11 | P5 | 17 |
