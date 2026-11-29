# Contributing

## Setup

```bash
just setup   # Python 3.13 venv via uv, bun workspaces, .env
just dev     # API :8470 + UI :5173
```

## Before a PR

```bash
just check   # ruff, pytest, TypeScript typecheck
bun run lint # biome
```

- **Tests.** New logic gets a test. A bug fix gets a regression test that fails before the fix and passes after.
- **SQL.** Parameterized queries only: go through SQLAlchemy, never build SQL with f-strings.
- **Routes stay thin.** Business logic lives in `backend/meetings/` or `backend/memory/`, not in `backend/routes/`.
- **Logging.** Use `logging`, not `print`, and never log transcript text or keys.
- **i18n.** UI strings go in every locale: `web/src/i18n/locales/en`, `ru` and `kk`. Meeting content (titles, quotes) is never translated.
- **Prompts and extraction.** Run `just eval` before and after, and put both numbers in the PR.

## Commits

Use short imperative subjects (`Add consent check to upload`), one logical change per commit.

## Ways to help

- **Translations.** Add a locale folder next to `web/src/i18n/locales/en` and register it in `web/src/i18n/index.ts`.
- **Eval cases.** A tricky meeting moment (a hedge, a reversal, an injection) as JSON in `backend/tests/eval_cases/`. See its README for the format.
- **Providers.** New ASR or LLM backends go behind the interfaces in `backend/transcription/` and `backend/ai/providers/`.
- **Bugs.** Use the issue templates. Never attach real people's meetings without their consent.

By contributing you agree to the [Code of Conduct](CODE_OF_CONDUCT.md) and to license your work under the MIT license.
