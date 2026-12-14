# Roadmap

Target: **v1.0 is a version a small team (a student club, a 5–20 person startup) can self-host and trust with real meetings.** Every milestone ends with something you can demo.

## v0.2: Foundation (released)

Goal: make the codebase our own and close the gaps that blocked any real use.

- [x] Remove the code inherited from the voice-studio starting point (TTS, model downloads, captures, desktop build)
- [x] One name, one port (8470), one version across backend, web, Docker and just
- [x] API-key auth: bearer token for agents, HttpOnly session cookie for the browser
- [x] Server refuses to bind a public interface without a key
- [x] Consent required on upload, stored with the meeting
- [x] Real MCP tools: `list_meetings`, `list_commitments`, `ask`
- [x] Dockerfile and compose that actually build (web bundle plus API, non-root user, loopback port)
- [x] Login screen, consent dialog, sign-out
- [x] README, `.env.example`, security policy
- [x] Playwright web tests in CI, against a seeded demo dataset (`just seed-demo`)
- [x] Tag `v0.2.0`

## v0.3: Measured quality (current)

Goal: know how good the extraction is on real meetings, not on seeded data.

- [x] Messy synthetic recording (`scripts/make_messy_meeting.py`: pauses, sighs, fast speech, overlap, a Russian aside) run end to end through local transcription. Found and fixed: dropped Russian line, timestamps ~8 s early after long pauses, an empty report shown as "no decisions" when extraction had no key
- [x] First real-recording run (2026-11-10): AMI ES2002a (EN), a Russian government session, a Russian interview, a Kazakh FLEURS clip, all auto-detected, local `large-v3-turbo`. Found and fixed: SQLite "database is locked" when two meetings overlap (write transaction held across LLM calls), long meetings silently cut to the first 120 segments, RU items written in English, verbatim duplicate items, copilot dead when embeddings 402, meetings stuck forever after a restart, 500 on binary bodies to JSON routes
- [x] Customer walkthrough (2026-11-10, KK/RU/EN interface): summary written in the reader's language from cited items only, minutes copy/download as Markdown, copilot suggested questions, localized extraction warning with raw provider text folded away, dashboard shows "—" instead of 0% when nothing was fact-checked, `<html lang>` follows the UI language
- [x] Copilot redesigned as a modern answer engine (Perplexity/Claude style): numbered source cards before the answer, each seeking the audio; answers rendered as paragraphs and lists; copy button; New chat; centered empty state with starter questions; rounded auto-growing composer with an inline send button; ids the model leaks into prose are turned into citations and removed from the text
- [ ] AMI precision: after windowing, every ground-truth item is found (€25 price, international, €12.50 cap, the three role assignments), but setup and icebreaker chatter is extracted too (38 items for ~8 real ones). A "skip logistics" prompt rule is in; re-measure
- [ ] Copilot on the free model fails about 2 times in 3 on a Kazakh question about a Russian meeting: hidden reasoning loops until the token budget runs out, even at 6000. Needs a stronger model, or translate the question first
- [x] Speaker diarization on the default path (every real meeting showed 0 speakers, so commitments have no owner)
- [ ] Record 5–10 real meetings (with consent), English and Russian, and annotate the decisions, actions and commitments by hand
- [ ] Add them to `backend/eval` as frozen cases; report precision and recall per item type
- [ ] Embeddings provider that works on the free path (local `bge-m3` via an OpenAI-compatible server), so cross-language retrieval is measured with real vectors instead of the stub
- [ ] `just eval-ci` gates PRs on a regression threshold
- [ ] Publish the numbers in the README, including where it fails

## Future additions (from the 2026-11-10 customer audit)

Ranked by how much a customer would notice. None of these are scheduled yet.

- [x] Speaker diarization on by default, so commitments get owners and "Most active people" fills in (blocks the commitments pitch)
- [ ] A stronger default model (paid or local) for the copilot and extraction: fixes Kazakh-question loops, item repetition and wrong-language items
- [ ] Local embeddings (`bge-m3`) so the fact-checker, topics and retrieval work without OpenRouter credits
- [x] Summary uses the recording date, not the upload date (a 2008 meeting is summarised as "held 2026-11-10")
- [x] Meetings list: language badge, item counts, one-line gist, search
- [ ] Dashboard: upload call-to-action on an empty or new org; top risks shown in the reader's language
- [ ] Russian interviews: action items come out as past activities ("worked on X"), not tasks; tighten the action-item definition
- [ ] Kazakh transcription: ~1 word in 6 wrong and no punctuation on `large-v3-turbo`; try a Kazakh fine-tune and add punctuation restoration
- [ ] Audio player stuck on "loading" until the first play on some recordings
- [ ] Cross-meeting memory surfaced in the UI ("you promised this three weeks ago")
- [ ] Positioning: lead with Kazakh/Russian/English code-switching, local transcription, every claim cited with an audio jump, and in-country data for government and enterprise

### Copilot, next steps toward a modern AI chat

- [x] Stream the answer token by token, with a Stop button (`POST /api/meetings/{id}/ask/stream`, NDJSON). The free model still thinks silently first, so the dots stay until it starts writing
- [x] Inline citation markers `[1]` in the answer text, linked to the source cards
- [ ] Follow-up questions keep context (today every question is answered alone)
- [ ] Keep the conversation per meeting across reloads; copy the whole thread as Markdown
- [x] Copilot fills the meeting view on small screens and keeps the audio player available
- [x] Org-wide copilot page at `/copilot`; says "nothing is searchable yet" instead of "not discussed" when no records are indexed. Not streamed yet
- [ ] Suggested follow-ups generated from the answer, not only the three fixed starters

### Design audit (2026-11-10)

- [x] Dead navigation: `/copilot` (org-wide copilot) and `/library` (document upload and list) now exist
- [ ] Top bar holds only the language toggle: add global search, an upload shortcut and a session/sign-out menu
- [ ] Meetings list is a bare column on a wide screen: add language badge, duration, item counts, a one-line gist, search and sort
- [ ] Summary tab: the four count cards should open their tabs; the area below the summary is empty on a wide screen
- [x] Meeting header: "Speakers: —" reads as broken; say "not separated" until diarization lands
- [ ] Extraction warning takes ~80 px on every visit; make it dismissible per meeting
- [ ] Dashboard quality card: a bare "—" looks like a rendering glitch; label it "not checked yet"
- [ ] Dashboard "Most active people" empty state should explain why (no speaker separation), not just "no activity"
- [ ] Top risks mix languages (English items next to Russian ones); show the meeting's language or offer the reader's language
- [ ] Audio player shows "Loading audio…" with a disabled play button until the whole file is decoded; allow play while the waveform loads

## v0.4: Teams

Goal: more than one person, more than one team, on one install.

- [x] User accounts (email + password or magic link), roles from the existing `UserRole`
- [x] Every route scoped to the caller's organization, not just the copilot and MCP
- [x] Per-user API tokens for agents, revocable
- [x] Audit log of who listened to or exported what
- [ ] Local-only mode: faster-whisper transcription (done: `TRANSCRIPTION_PROVIDER=faster_whisper`) plus an Ollama model, so no audio leaves the machine

## v1.0: Ship

- [ ] Hosted demo with seeded, consented sample meetings
- [ ] Two-minute demo video
- [ ] Backup and restore for the data directory
- [ ] Upgrade path: migrations tested from v0.2 data
- [ ] Docs site: setup, providers, MCP, privacy model

## 2027 roadmap: decision & commitment OS

Strategy, the full feature catalogue (IDs below) and the architecture are in [strategy/PRODUCT-STRATEGY-2027.md](strategy/PRODUCT-STRATEGY-2027.md). It is based on [research/enterprise-research-2026-12.md](research/enterprise-research-2026-12.md). Build prompts: [prompts/](prompts/README.md) (one prompt = one worktree = one PR).

Positioning: the system of record for decisions and commitments. Capture (meetings, negotiations, live interpretation, voice) feeds the ledger. The deployment wedge is Kazakhstan's secretariat loop; outside Kazakhstan the entry points are sovereign deployment and the negotiation room.

### P1 Ledger core (Jan–Feb 2027): absorbs v0.3 remainder and v0.4
Exit: 10 annotated real meetings; precision ≥ 0.8 on поручения with an owner and deadline.
- [ ] 01 Speaker diarization on by default (C1)
- [ ] 02 Typed ledger: поручения, commitments, decisions with dissent and supersession, concessions (M1 M2 M3 M9)
- [ ] 03 Users, org scoping on every route, audit log (P1 P2 M6)
- [ ] 04 AI label + approval flow + minutes editor + KK version (P6 U5 G5)
- [ ] 05 Telegram bot + MCP v2 ledger tools (X2 X14)
- [ ] 06 Server Kazakh TTS, Whisper silence filter, GPU, bilingual captions (C2 C3 C4 U3)
- [ ] 07 "My work" home + global search (U1 U4)

### P2 Secretariat loop, KZ wedge (Mar–May 2027)
Exit: paid pilot with one Samruk subsidiary or bank; ≥ 70% of поручения have an owner and deadline within 24 h.
- [ ] 08 Connector SDK + Bitrix24 + webhooks/public API (X13 X1 X15)
- [ ] 09 ЭЦП signing via NCALayer (X3)
- [ ] 10 Протокол → поручения → chaser → справка об исполнении, agenda/report agents (A1 G2 G3 G4 I5 I7 G8)
- [ ] 11 Negotiation room, entity graph, counterparty dossier, brief, follow-up (A4 M4 M5 I3 G1)
- [ ] 12 On-prem appliance, Postgres, model router, default redaction, admin console (P3 P4 P7 P8 P11)
- [ ] 13 Evidence hashes, retention, legal hold, handover pack, glossary (M7 M8 M10 M11)
- [ ] 14 Kazakh ASR fine-tune + code-switching eval (C5 C6)
- [ ] 15 Mobile PWA capture, document ingest, consent engine, chair mode (C10 C12 C16 U2)

### P3 Enterprise readiness + global capture (Jun–Aug 2027)
Exit: 2 KZ pilots + 1 global design partner; security questionnaire passes.
- [ ] 16 Zoom RTMS, Teams/Meet transcripts, email/Telegram ingest, Slack/Teams bot (C7 C8 C9 C13 X10)
- [ ] 17 Documentolog (→ ЕСЭДО) and 1C connectors (X4 X5)
- [ ] 18 SSO/SCIM, KZ/EU/UAE tenants, residency, observability, billing, compliance packs (X16 P5 P9 P10 P13 M12)
- [ ] 19 Board, bank-committee and GR modules, compliance agent (A2 A3 A8 G7 I13)
- [ ] 20 Construction claims, contradiction detector, risk score, precedents (A5 I2 I4 I6)

### P4 Verticals + agents (Sep–Dec 2027)
Exit: first paid vertical module beyond the secretariat; first non-KZ revenue.
- [ ] 21 Investment-committee memory, procurement and sales apps (A6 A9 A10)
- [ ] 22 Live negotiation coach, voice Q&A (I10 U7)
- [ ] 23 Field mode + HSE shift handover (C14 A7)
- [ ] 24 Arabic, Uzbek, Turkish, Chinese language packs (C15)

### P5 Decision OS (2028)
- [ ] 25 Promise vs reality across SAP/CLM/CRM, strategy alignment, M&A log (I11 I12 X9 X11 A11)
- [ ] Akimat/ministry edition, HR and IR modules, partner/white-label edition (A12 A13 A14 P12)

## Not planned

- Visible bots that join Zoom or Meet calls as a participant. Zoom RTMS streams (C7) and post-meeting transcript imports (C8, C9) are planned, behind the consent engine (C16).
- A desktop app. It is a web app; run it locally or on a server; mobile capture is a PWA.
