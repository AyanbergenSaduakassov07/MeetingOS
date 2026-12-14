# MeetingOS 2027: features, development strategy, architecture

Source research: [enterprise-research-2026-12.md](../research/enterprise-research-2026-12.md), [competitors-2026-12.md](../research/competitors-2026-12.md), raw reports in `docs/research/sources-2026-12/`.
Roadmap: [ROADMAP.md](../ROADMAP.md). Build prompts: [docs/prompts/](../prompts/README.md).

## 1. Positioning

**MeetingOS is the system of record for decisions and commitments.** ERP stores transactions, CRM stores customers, the document system stores documents. MeetingOS stores what was decided, why, who promised what to whom, and whether it was done. Every record links back to the exact moment someone said it.

Meetings, negotiations, live interpretation and voice are how records get into the system. They are not the product.

| Market | One-line pitch |
|---|---|
| Kazakhstan / Central Asia | «Протокол → поручения → контроль исполнения → справка, с ЭЦП, на казахском и русском, на ваших серверах.» |
| Gulf / sovereign funds / state holdings | "Investment-committee and board memory: every approval, condition and dissent, cited, on-prem, in Arabic/English." |
| Global enterprise / EPC / banks | "The decision and commitment ledger your Copilot doesn't keep: cross-meeting, evidence-grade, sovereign-deployable." |

## 2. Product principles (they decide ties)

1. **Evidence first.** No record without a quote and a timestamp. If there is no source, there is no claim.
2. **Write back, don't pull in.** Results land in Bitrix, 1C, Teams, Jira or Telegram. Users should not have to visit a new app every day.
3. **Human approves, AI drafts.** Every official artifact (minutes, letters, reports) is labelled AI-drafted until a named person approves it. This matches the Kazakhstan AI Law and the EU AI Act, and buyers trust it.
4. **Sovereign by default.** Every feature must run on a single on-prem box with local models. Cloud is an option, not a requirement.
5. **Multilingual is native.** KK/RU/EN on day one, AR/UZ/TR/ZH next. Records are stored in their source language and rendered in the reader's language.
6. **Measured.** Every AI feature ships with an eval case and a metric the buyer cares about: share of поручения with an owner within 24 h, overdue rate, secretary hours saved.

## 3. Feature catalogue

IDs are stable; the roadmap and prompts reference them. **Market:** KZ = Kazakhstan/CA-first, G = global-first, B = both. **Size:** S ≤ 1 week, M 1–3 weeks, L 1–2 months, XL a quarter. **Phase:** P1–P5 (section 4).

### 3.1 Capture: get every agreement into the system

| ID | Feature | Market | Size | Phase |
|---|---|---|---|---|
| C1 | **Speaker diarization by default** (pyannote / local), with names learned from voice enrollment and calendar attendees | B | M | P1 |
| C2 | **Server-side Kazakh TTS** (ISSAI / Piper KK; Yandex SpeechKit as a cloud fallback) for live voice output | KZ | M | P1 |
| C3 | Whisper silence-hallucination filter (VAD gate + blocklist of "Thank you." and "Продолжение следует") | B | S | P1 |
| C4 | Apple MPS / CUDA acceleration and model tiering (turbo for live, large for final) | B | S | P1 |
| C5 | **Kazakh ASR fine-tune** plus punctuation restoration; domain vocabularies (oil & gas, banking, construction, government) | KZ | L | P2 |
| C6 | Code-switching ASR evaluation set (KK↔RU mid-sentence) with published WER | KZ | M | P2 |
| C7 | **Zoom RTMS** live capture (no visible bot) | G | M | P3 |
| C8 | **Microsoft Teams** post-meeting transcript ingest via Graph `getAllTranscripts` | G | M | P3 |
| C9 | Google Meet transcript ingest (within the 30-day retention window) | G | S | P3 |
| C10 | **Mobile capture app** (PWA first): record in the room, offline queue, upload when online | B | M | P2 |
| C11 | Phone/SIP dial-in capture for calls with counterparties | B | L | P4 |
| C12 | Document ingest: contracts, term sheets, board packs, служебные записки (PDF/DOCX/scans with OCR KK/RU) | B | M | P2 |
| C13 | Email and Telegram thread ingest (forward-to-address / bot) so written agreements join spoken ones | B | M | P3 |
| C14 | **Field mode**: shift handover and toolbox-talk capture on a rugged tablet, offline, push-to-talk | B | M | P4 |
| C15 | Arabic, Uzbek, Turkish and Chinese ASR plus translation packs | G/CA | M each | P4 |
| C16 | **Consent engine**: per-jurisdiction notice, verbal consent detection, "off the record" voice command that pauses capture | B | M | P2 |

### 3.2 Company memory: the core

| ID | Feature | Market | Size | Phase |
|---|---|---|---|---|
| M1 | **Commitment ledger**: owner, counterparty, deadline, quote, status, history. Supports internal поручения and external promises | B | M | P1 |
| M2 | **Decision register** with supersession chains, rationale, dissent (особое мнение), quorum and voting record | B | M | P1 |
| M3 | Typed record model: decision, поручение, commitment, risk, concession, condition, open question, assumption, KPI target | B | M | P1 |
| M4 | **Entity graph**: people, organizations, counterparties, contracts, projects and assets, linked to every record | B | L | P2 |
| M5 | **Counterparty dossier**: every meeting, promise, concession and contradiction with company X | B | M | P2 |
| M6 | Permission model: records inherit access from the meeting (private/team/org) plus source-system ACLs | B | M | P1 |
| M7 | **Immutable evidence store**: SHA-256 audio and transcript hashes, append-only event log, legal hold | B | M | P2 |
| M8 | Retention policies per record type and jurisdiction (ARDFM Res. 35 permanent, GDPR minimisation, custom) | B | S | P2 |
| M9 | Bilingual records: source-language quote plus a reader-language rendering, with the translation marked as a translation | B | S | P1 |
| M10 | **Knowledge handover pack** on role change or exit: open commitments, decisions owned, counterparties, context | B | S | P2 |
| M11 | Glossary and canonical names per org (aliases, transliteration KK/RU/EN: «Самрук-Энерго» = Samruk-Energy) | B | S | P2 |
| M12 | Data residency tags on every record (stored in KZ / EU / UAE), enforced at query and export | B | M | P3 |

### 3.3 Intelligence: reason over the memory

| ID | Feature | Market | Size | Phase |
|---|---|---|---|---|
| I1 | **Org Q&A with citations to the moment**, permission-aware, cross-language (ask in KK, answer from RU meetings) | B | M | P1 |
| I2 | **Contradiction detector**: new statement vs. prior decision, contract clause, or public disclosure | B | L | P3 |
| I3 | **Pre-meeting / negotiation brief**: open items, history with the counterparty, their past positions, our red lines | B | M | P2 |
| I4 | **Execution-risk score** per поручение (owner load, past slippage, dependency, vague wording) | B | M | P3 |
| I5 | Vague-commitment detector ("we'll look into it"): prompts the chair to set an owner and deadline before closing | B | S | P2 |
| I6 | Precedent search: "have we decided something like this before, and how did it go?" | B | M | P3 |
| I7 | Weekly **executive digest**: decided, slipped, at risk, contradicted, in the reader's language | B | S | P2 |
| I8 | Meeting-cost and decision-latency analytics (time from first discussion to decision, meetings per decision) | G | M | P3 |
| I9 | Topic and theme tracking across the org (what is the board spending its time on?) | B | S | P3 |
| I10 | **Live negotiation coach**: tracks concessions in real time, warns when a red line is approached, suggests trades | B | L | P4 |
| I11 | Promise-vs-reality reconciliation: commitments checked against task, ERP, CRM or CLM status | B | L | P4 |
| I12 | Strategy alignment: map decisions to strategic goals or OKRs; flag orphan work | G | M | P4 |
| I13 | Regulatory commitment tracker: obligations made to regulators and ministries, with deadlines and evidence | B | M | P3 |
| I14 | Sentiment and tension timeline per meeting (stays internal; never used to judge individuals) | G | S | P5 |

### 3.4 Department apps: a workflow per buyer

| ID | App | Buyer | Market | Size | Phase |
|---|---|---|---|---|---|
| A1 | **Secretariat / контроль исполнения**: протокол template → согласование route → ЭЦП → поручения → reminders → escalation → semi-annual execution certificate (справка об исполнении) | Corporate secretary, CEO office | KZ | L | P2 |
| A2 | **Board & committee module**: agenda builder, board pack Q&A, minutes in house style, dissent capture, matters-arising carry-over | Corp sec, GC | B | L | P3 |
| A3 | **Credit/risk committee for banks**: minutes with dissent, permanent A/V archive, regulator export pack | Bank corp sec, CRO | KZ | M | P3 |
| A4 | **Negotiation room**: live KK/RU/EN interpretation, concessions ledger, bilingual "agreed points" both sides confirm, follow-up letter | BD, procurement, GR | B | L | P2 |
| A5 | **Construction/EPC claims**: verbal instruction → notice letter within the contract deadline → claim evidence pack (quotes, dates, audio) | Contract manager, PM | B | L | P3 |
| A6 | **Investment committee memory**: IC memo intake, conditions precedent tracking, approval record, post-investment promise monitoring | Fund CIO, IC secretary | G | L | P4 |
| A7 | **HSE / shift handover**: structured handover summary, open hazards, CAPA from incident reviews, multilingual field crews | Ops, HSE | B | M | P4 |
| A8 | **GR / government relations**: commitments to ministries and akimats, delegation visit packs, bilingual records | GR director | KZ | M | P3 |
| A9 | **Procurement / tender committee**: committee protocol, supplier promise tracker, negotiation brief from past rounds | CPO | B | M | P4 |
| A10 | **Sales / key accounts**: call → CRM update (Bitrix CRM, amoCRM, Salesforce), mutual action plan, deal risk | CRO | B | M | P4 |
| A11 | **M&A integration decision log**: Day-1/100-day decisions, owner tracking, synergy commitments | Corp dev | G | M | P5 |
| A12 | **Akimat / ministry edition**: совещания, поручения from ЕСЭДО, citizen-reception records, KK-first | Government | KZ | L | P5 |
| A13 | HR: grievance and works-council records with heavy redaction and restricted retention | CHRO | G | M | P5 |
| A14 | IR: Q&A bank and disclosure-consistency check before earnings calls | IR | G | M | P5 |

### 3.5 Integrations: embed in the systems of record

| ID | Integration | Market | Size | Phase |
|---|---|---|---|---|
| X1 | **Bitrix24** (cloud and on-prem): tasks, chat bot, calendar, CRM activity, marketplace app | KZ | M | P2 |
| X2 | **Telegram bot** (Aitu next): my поручения, done/extend, escalation, Q&A, voice-note capture | KZ | S | P1 |
| X3 | **NCALayer ЭЦП** signing of minutes and letters; signature verification on import | KZ | M | P2 |
| X4 | **Documentolog** API: send протокол/letters into the document system, get the registration number, path to ЕСЭДО | KZ | M | P3 |
| X5 | **1C** (ДО and ERP via OData/HTTP services): approval routes, поручения as tasks, counterparty lookup | KZ | L | P3 |
| X6 | Microsoft 365: Teams/Outlook calendar, Planner/To Do tasks, SharePoint posting, Entra ID SSO | G | M | P3 |
| X7 | Google Workspace: Calendar, Meet, Docs, Tasks | G | M | P3 |
| X8 | Jira / Confluence (and Yandex Tracker/Wiki) | B | S | P3 |
| X9 | Salesforce and HubSpot (activity, next step, field updates) | G | M | P4 |
| X10 | Slack and Teams chat bot (the Telegram bot's twin for global pilots) | G | S | P3 |
| X11 | Directum RX, SAP S/4HANA / Ariba, Icertis/Ironclad CLM | B | L | P5 |
| X12 | Board portals (Diligent export/import) | G | M | P5 |
| X13 | **Connector SDK**: one interface (`push_task`, `sync_status`, `post_minutes`, `fetch_context`) so new systems take days | B | M | P2 |
| X14 | **MCP server v2**: ledger tools (list/update commitments, decisions, dossier, brief) with per-user tokens and scopes | B | S | P1 |
| X15 | Outbound webhooks and a public REST API with OpenAPI docs | B | S | P2 |
| X16 | SSO: SAML/OIDC (Entra, Keycloak, Google), SCIM user provisioning | G | M | P3 |

### 3.6 Agents: work done for people, with a human gate

| ID | Agent | Market | Size | Phase |
|---|---|---|---|---|
| G1 | **Follow-up agent**: drafts the follow-up letter or служебная записка after the meeting and sends it on approval | B | S | P2 |
| G2 | **Chaser agent**: reminds owners at T-2d, on the due date and when overdue; escalates to the chair; collects status replies | B | M | P2 |
| G3 | **Agenda agent**: builds the next agenda from open items, overdue поручения and unresolved questions | B | S | P2 |
| G4 | **Report agent**: weekly execution report, quarterly справка об исполнении, board "matters arising" | B | S | P2 |
| G5 | **Translation agent**: produces the state-language (KK) version of minutes, marked as a translation, for approval | KZ | S | P1 |
| G6 | **Prep agent**: runs 24 h before a meeting and sends the brief to attendees | B | S | P3 |
| G7 | **Compliance agent**: checks minutes for required fields (quorum, dissent, conflicts of interest) before signing | B | M | P3 |
| G8 | Agent audit trail: every agent action links to the approving human and the triggering record | B | S | P2 |

### 3.7 Platform, trust and deployment

| ID | Feature | Market | Size | Phase |
|---|---|---|---|---|
| P1 | **Multi-tenant orgs, users, roles**, every route org-scoped (finishes v0.4) | B | M | P1 |
| P2 | Audit log of who viewed, listened to, exported or approved what | B | S | P1 |
| P3 | **Postgres option** next to SQLite; migrations tested from v0.2 | B | M | P2 |
| P4 | **On-prem appliance**: one `docker compose` / Helm chart, air-gapped install, local LLM (Qwen/Llama-class via vLLM or Ollama), local embeddings (bge-m3) | B | L | P2 |
| P5 | Kazakhstan cloud tenant (KZ data centre) and EU/UAE tenants | B | M | P3 |
| P6 | **AI-output labelling and approval state** on every artifact (KZ AI Law, EU AI Act) | B | S | P1 |
| P7 | Model router: per-task model choice (cheap/local for extraction, strong for Q&A), cost and egress logging per org | B | M | P2 |
| P8 | PII redaction on by default for cloud calls, including names (closes the gap noted in memory) | B | M | P2 |
| P9 | Security pack: SOC 2-style controls, pen-test, ISO 27001 readiness, KZ Resolution 832 checklist | B | L | P3 |
| P10 | Backup/restore, HA mode, observability (OpenTelemetry), usage metering | B | M | P3 |
| P11 | Admin console: org settings, retention, connectors, models, usage, approvals queue | B | M | P2 |
| P12 | White-label / partner edition for integrators (KZ system integrators, Big-4 advisors) | B | M | P4 |
| P13 | Billing: org licence plus event-hours for live interpretation; on-prem annual licence | B | S | P3 |

### 3.8 Experience

| ID | Feature | Market | Size | Phase |
|---|---|---|---|---|
| U1 | **"My work" home**: my поручения, my decisions to make, meetings today with briefs | B | S | P1 |
| U2 | Chair mode during the meeting: live list of decisions and поручения, "confirm owner/deadline" prompts before closing | B | M | P2 |
| U3 | Bilingual side-by-side captions and a presenter view with both languages | B | S | P1 |
| U4 | Global search and a ⌘K command bar over all records | B | S | P1 |
| U5 | Minutes editor with tracked changes and a redline approval flow | B | M | P2 |
| U6 | Mobile-first approval: approve minutes, sign with ЭЦП/eGov mobile, mark done | KZ | M | P3 |
| U7 | Voice Q&A: ask the company memory by voice in KK/RU/EN and hear the answer | B | S | P3 |
| U8 | Accessibility: WCAG 2.2 AA, captions for the hearing impaired at public events | B | S | P2 |

## 4. Development strategy

### 4.1 Phases

Each phase ends with a demo to a real buyer and a measured metric.

| Phase | Window | Theme | Exit criterion |
|---|---|---|---|
| **P1 Ledger core** | Jan–Feb 2027 | Turn meetings into a trustworthy commitment and decision ledger | 10 real meetings annotated; precision ≥ 0.8 on поручения with owner and deadline; owners filled thanks to diarization |
| **P2 Secretariat loop (KZ wedge)** | Mar–May 2027 | Протокол → approval → ЭЦП → поручения in Bitrix/Telegram → chase → справка; on-prem box | Paid pilot signed with one Samruk subsidiary or bank; ≥ 70% of поручения have an owner and deadline within 24 h |
| **P3 Enterprise readiness + global capture** | Jun–Aug 2027 | Documentolog/1C, M365/Zoom/Meet, SSO, board and bank modules, security pack | 2 KZ pilots plus 1 global design partner (EPC or fund); security questionnaire passes |
| **P4 Verticals + agents** | Sep–Dec 2027 | Negotiation coach, IC memory, HSE handover, procurement, CRM; AR/UZ/TR/ZH | First paid vertical module outside the secretariat; first non-KZ revenue |
| **P5 Decision OS** | 2028 | Promise-vs-reality across ERP/CLM, M&A, akimat edition, IR, partner channel | Multi-module contracts at holding level; partner-sold deals |

### 4.2 Two-track go-to-market

| | Kazakhstan / Central Asia | Global (Gulf, EU, CIS diaspora, EPC worldwide) |
|---|---|---|
| Entry buyer | Corporate secretary / CEO office of a Samruk subsidiary; bank corp sec | Fund IC secretary; EPC contract manager; GC of a mid-cap |
| Wedge | Secretariat loop (A1) + ЭЦП + KK | Commitment ledger + negotiation room (A4) + sovereign deploy |
| Channel | Astana Hub residency → Samruk priority IT registry → SKSTORE; system integrators | Design partners, then partners (Big-4, Microsoft/Zoom marketplaces) |
| Deployment | On-prem or KZ data centre | Customer VPC, UAE/EU tenant, or on-prem |
| Compliance proof | PD law Art. 12, AI Law 230-VIII, Res. 832, ARDFM 35/188 | GDPR, EU AI Act, SOC 2 Type I → II, ISO 27001 |
| Languages | KK/RU/EN | EN/AR/RU/TR/ZH |
| Investor story | "Kazakhstan's GovTech/EnterpriseTech champion, regulator-aligned" | "System of record for decisions, sovereign-first, proven in a hard multilingual market" |

**Rule:** one codebase and one product. Markets differ only in connectors, language packs, templates and deployment profiles, which are configuration rather than forks.

### 4.3 How we build

- **Ledger first, apps second.** A1–A14 are thin layers over M1–M4 plus a template plus connectors. If an app needs a new table, the core model is wrong.
- **Connector SDK (X13) before the second connector.** Bitrix is built against the SDK interface, so 1C, Jira and M365 are adapters, not rewrites.
- **Eval-gated AI.** Each extraction or agent change needs a frozen case in `backend/eval` and must pass `just eval-ci`.
- **Design partners pay.** Paid pilots of 8–12 weeks with metrics agreed up front. Free pilots slip.
- **Two agents, one repo** (Claude + Codex): one worktree per prompt, the integrator merges `agent/*` branches, and one Opus review per finished module.

## 5. Architecture

### 5.1 Target logical architecture

```
┌──────────────────────────── Clients ────────────────────────────┐
│ Web app (React) · PWA mobile/field · Telegram/Aitu/Slack/Teams   │
│ bots · MCP clients (Claude, Copilot Studio, AlemLLM agents)      │
└───────────────┬─────────────────────────────────────────────────┘
                │ HTTPS (session cookie / bearer / OIDC)
┌───────────────▼──────────────── API gateway (FastAPI) ───────────┐
│ auth · org scoping · rate limits · audit log · OpenAPI · webhooks│
└──┬──────────────┬──────────────┬───────────────┬────────────────┘
   │              │              │               │
┌──▼─────────┐ ┌──▼──────────┐ ┌─▼────────────┐ ┌▼───────────────┐
│ Capture    │ │ Ledger      │ │ Intelligence │ │ Workflow &     │
│ - live ASR │ │ (core)      │ │ - extraction │ │ agents         │
│ - batch ASR│ │ - records   │ │ - Q&A / RAG  │ │ - approvals    │
│ - diarize  │ │ - events    │ │ - briefs     │ │ - signing      │
│ - TTS      │ │ - entities  │ │ - contradict.│ │ - chaser/sched │
│ - ingest   │ │ - ACL       │ │ - risk score │ │ - templates    │
│   (docs,   │ │ - retention │ │ - eval       │ │ - reports      │
│   email,   │ │ - evidence  │ └──────┬───────┘ └──────┬─────────┘
│   Zoom,    │ │   hashes    │        │                │
│   Graph)   │ └──────┬──────┘        │                │
└─────┬──────┘        │               │                │
      │        ┌──────▼───────────────▼────────────────▼──────┐
      │        │ Job queue (arq/Redis or SQLite-backed queue)  │
      │        └──────┬───────────────────────────────────────┘
┌─────▼───────────────▼────── Storage ────────────────────────────┐
│ Postgres (or SQLite single-box) · pgvector / sqlite-vec          │
│ Object store (local FS / S3 / MinIO) for audio + docs, hashed    │
│ Append-only event log (records + agent actions)                  │
└──────────────────────────────────────────────────────────────────┘
┌──────────────────── Model layer (router) ───────────────────────┐
│ ASR: faster-whisper (+KK fine-tune), Zoom/Graph transcripts      │
│ Diarization: pyannote · TTS: Piper/ISSAI KK, cloud fallback      │
│ LLM: local (vLLM/Ollama: Qwen/Llama-class) or cloud (Claude,     │
│      Gemini, OpenAI-compatible) per task, per org policy         │
│ Embeddings: bge-m3 local · Redaction before any egress           │
└──────────────────────────────────────────────────────────────────┘
┌──────────────────── Connectors (SDK X13) ───────────────────────┐
│ Bitrix24 · Telegram/Aitu · NCALayer · Documentolog · 1C ·        │
│ M365 · Google · Zoom RTMS · Jira · Salesforce · amoCRM · SAP     │
└──────────────────────────────────────────────────────────────────┘
```

### 5.2 Core data model changes (evolve, don't rewrite)

The existing `Evidence` / `EvidenceCitation` / `DecisionEvent` tables already hold cited items, and `DecisionStatus` already includes `SUPERSEDED`. Extend them; don't replace them.

| Change | Why |
|---|---|
| `record_kind` enum extended: `poruchenie`, `commitment`, `concession`, `condition`, `assumption`, `open_question` | M3 |
| `owner_id`, `counterparty_entity_id`, `due_at`, `status`, `priority` on actionable kinds; status history in `record_events` (generalise `DecisionEvent`) | M1, M2 |
| `entities` + `entity_aliases` + `record_entities` | M4, M5, M11 |
| `approvals` (artifact, state draft→review→approved→signed, approver, signature blob, AI-label) | A1, P6, X3 |
| `external_links` (record ↔ system, external id, last sync, direction) | X13 |
| `evidence_hashes` (object sha256, chain hash, created_at) and `legal_holds` | M7 |
| `retention_policies` per org × kind × jurisdiction | M8 |
| `residency` column on org and object (kz/eu/uae/onprem) | M12 |
| `agent_runs` (agent, trigger record, proposed action, approver, outcome) | G8 |

### 5.3 Deployment profiles

| Profile | Who | Stack |
|---|---|---|
| **Single box** (today) | Pilots, small teams | One container, SQLite + sqlite-vec, local FS, faster-whisper, Ollama |
| **On-prem enterprise** | Samruk group, banks, government | Docker Compose or Helm; Postgres + pgvector, MinIO, Redis queue, vLLM on 1–2 GPUs (L40S/A100 class), Keycloak SSO, air-gap installer with signed model bundle |
| **Sovereign cloud** | KZ tenant, UAE/EU tenants | Kubernetes per region, one DB per tenant, region-pinned storage, egress policy per org |
| **Hybrid** | Global enterprise | Capture/ledger in customer VPC; optional cloud LLM via redaction gateway |

**Sizing rule of thumb [О]:** one L40S-class GPU handles ~6–8 concurrent live streams with turbo ASR, or batch transcription at ~30× real time. LLM extraction runs on a 14–32B local model at Q4/Q8. Validate during the P2 pilot.

### 5.4 Model strategy

- **Router (P7):** each task (`live_asr`, `final_asr`, `diarize`, `extract`, `verify`, `answer`, `translate`, `tts`) gets an org policy of `local_only`, `cloud_allowed`, or `cloud_preferred`, plus a model id. Every call is logged to `ProviderCall` with egress flags.
- **Default local stack:** faster-whisper large-v3-turbo (+KK fine-tune), pyannote 3.x, bge-m3, a Qwen-class 14–32B instruct model, and Piper/ISSAI KK TTS.
- **Cloud upgrade:** a strong frontier model for Q&A, briefs and contradiction, always after redaction (P8).
- **Evals:** per-language precision/recall per record kind, WER per language and code-switching, citation validity, and a contradiction-detector false-positive rate.

### 5.5 Security and compliance architecture

- Org-scoped queries are enforced in the service layer (never in route handlers) and tested by a cross-tenant test suite.
- Encryption at rest (DB plus object store) and TLS everywhere; customer-managed keys in the on-prem profile.
- Audit log is append-only; agent actions are always attributed to a human approver.
- Redaction gateway in front of any cloud model; residency checked before any egress.
- AI label is mandatory on artifacts until approval; the signed artifact stores the signature plus the hash of the exact text.
- Compliance packs as documents plus checklists: KZ (PD law, AI Law, Res. 832, ARDFM), EU (GDPR DPIA, AI Act transparency), SOC 2 control mapping.

### 5.6 Tech stack decisions

| Area | Decision | Reason |
|---|---|---|
| Backend | Keep FastAPI + SQLAlchemy; add Postgres as an option behind the same models | Existing code, fastest path |
| Queue | `arq` on Redis for multi-box; in-process queue on a single box | Long LLM/ASR jobs off the request path; avoids the SQLite write-lock issue |
| Vector | pgvector (Postgres) / sqlite-vec (single box) behind `memory/backends` | Already has a backend abstraction |
| Frontend | Keep React + i18n; add a PWA manifest for mobile/field | No second app |
| Bots | python-telegram-bot / aiogram; Bitrix imbot via REST | Small, standard |
| Signing | NCALayer from the browser (CAdES); server-side verification with a KZ PKI library | Legal validity in KZ |
| Infra | Docker Compose → Helm; OpenTelemetry; Sentry optional | Fits on-prem buyers |

## 6. Metrics we sell on

| Metric | Baseline source | Target in pilot |
|---|---|---|
| поручения with an owner and deadline within 24 h | Measured in week 1 of the pilot | ≥ 70% → 90% |
| Overdue поручения | Secretariat records | −30% |
| Secretary hours per meeting (minutes + report) | Time study | −60% |
| Time to send a signed протокол | Document system timestamps | 3 days → same day |
| Negotiation prep time | Interviews | −50% |
| Interpreter cost per negotiation day | Invoices | −50% (hybrid human + AI) |

## 7. Risks

| Risk | Mitigation |
|---|---|
| Documentolog/SKAI build the same feature | Integrate early (X4, X14 MCP); own capture, KK ASR, evidence-grade records |
| Microsoft adds KK and cross-meeting ledgers | Sovereign deploy, KZ-specific workflows (ЭЦП, справка), vertical apps |
| Local LLM quality is too low | Model router with cloud fallback after redaction; eval-gated |
| Long KZ procurement | Astana Hub plus SKSTORE route; paid pilot via a system integrator |
| Recording consent backlash | Consent engine (C16), "off the record" command, chair-controlled capture |
| Small team spread thin | Phase exit criteria; at most 2 parallel workstreams; apps are thin layers on the core |
