# Company-memory assistant: integrations and routine work to automate (KZ/CIS and global)

**Bottom line:** Build three outputs first: Bitrix24 (tasks, chat, calendar, CRM), Telegram (bot for поручения and reminders) and 1С/SED (протокол → согласование → поручения). They cover the CIS daily workflow end to end. Add NCALayer signing for the KZ-specific moat. Globally, Microsoft Graph plus the Zoom RTMS/Google Meet artifacts are table stakes for capture. The moat comes from owning the **commitment ledger**: every поручение with its quote, owner, deadline and status, synced into the systems where work gets done. Transcripts alone are not a moat.

Legend: **V** = verified this session in official docs. **P** = partial or secondary source. **U** = unverified.

## 1. Integration targets: what the APIs actually allow

| Target | Capability relevant to us | Status | Source |
|---|---|---|---|
| **Bitrix24** | REST `tasks.task.add` (REST 3.0 `/rest/api/`, not yet supported by the SDKs, so use raw HTTP); `calendar.event.add` (organizer = calling user); chat bots via `imbot.v2.Bot.register`; task-chat messages via `tasks.task.chat.message.send` | V | [tasks.task.add](https://apidocs.bitrix24.com/api-reference/tasks/tasks-task-add.html), [calendar.event.add](https://apidocs.bitrix24.com/api-reference/calendar/calendar-event/calendar-event-add.html), [bot register](https://apidocs.bitrix24.com/api-reference/chat-bots/chat-bots-v2/imbot.v2/bots/bot-register.html) |
| Bitrix24 AI hook | `ai.engine.register` plugs a custom AI engine into CoPilot. **Cloud only; not registered in the on-prem (коробка) edition.** Admin scope `ai_admin` | V | [ai.engine.register](https://apidocs.bitrix24.com/api-reference/ai/ai-engine-register.html) |
| Bitrix24 MCP | Docs-only MCP at mcp-dev.bitrix24.com (no data access). A workspace-action MCP is "being prepared for launch" | P | [apidocs MCP](https://apidocs.bitrix24.com/sdk/mcp.html), [product page](https://www.bitrix24.com/tools/hr_automation/mcp-server.php) |
| Bitrix CoPilot | "CoPilot Follow-up" posts a call summary to chat after group calls longer than 1 minute; CRM call-script scoring. I found no evidence that it creates tasks automatically | P | [helpdesk](https://helpdesk.bitrix24.com/open/25723104/), [AI guide](https://www.bitrix24.ru/journal/ii-bitrix24-vozmozhnosti/) |
| Bitrix24 share | 66% of CRMs detected on RU websites (technology-footprint proxy); vendor-cited J'son & Partners study ranks it #1 in RU. **No KZ figure found** | P | [wmtips](https://www.wmtips.com/technologies/crm/country/ru/), [Bitrix blog](https://www.bitrix24.ru/journal/bitrix24-lider-crm-rossii/) |
| **1С** (ERP, Документооборот) | Platform gives an automatic OData REST interface (CRUD on published metadata) plus custom HTTP services. I did not confirm the exact Поручение/Протокол совещания objects; check the "Средства интеграции" chapter on ИТС | P | [1C presentation](https://v8.1c.ru/upload/iblock/732/732a1276aece1c3d17a8f2ef828810dd.pdf), [ИТС ch.30](https://its.1c.ru/db/doc30/content/267/hdoc) |
| amoCRM/Kommo | API v4: add notes to leads/contacts/companies, call logging, webhooks | P | [add-notes](https://developers.kommo.com/reference/add-notes), [events & notes](https://kommo.com/developers/content/api_v4/events-and-notes) |
| Directum RX | OData integration exists (1С↔RX examples). Meeting/поручение API not documented publicly | U | [KuzSTU paper](https://science.kuzstu.ru/wp-content/Events/Conference/RM/2024/RM24/pages/Articles/031524.pdf) |
| **Documentolog** (KZ SED) | Open API (key on Start+/Business plans); iframe signing with an access token; ready connectors to 1C, Bitrix24, amoCRM, SAP; gov-exchange API; cross-border EDO with Kontur (RU) since Feb 2026 | P (marketing pages) | [integrations](https://documentolog.com/en/integrations), [API signing blog](https://documentolog.com/en/blog/podpisyvayte-dokumenty-v-lyubyh-servisah-s-pomoschyu-api-documentolog), [Kontur](https://kontur.ru/press/news/83362-kontur_i_documentolog) |
| ЕСЭДО (KZ gov) | Gateway between gov bodies and legal entities, operated by АО «НИТ». Private sector connects via certified SEDs (Documentolog/DOC24). No public API: **integrate through a SED, not directly** | P | [dogovor24](https://dogovor24.kz/info/?p=36349), [informburo](https://informburo.kz/novosti/pravitelstvo-dlya-grazhdan-podklyuchili-k-edinoy-sisteme-elektronnogo-dokumentooborota.html) |
| **NCALayer** (ЭЦП) | Local WebSocket server at `wss://127.0.0.1:13579`; CMS/CAdES signing from the browser (e.g. `createCAdESFromBase64`); official dev kit from НУЦ РК | P | [pki.gov.kz](https://pki.gov.kz/docs/nl_eng/), [Habr](https://habr.com/ru/post/509108), [ncalayer-js](https://seithq.gitbook.io/ncalayerjs/reference/client) |
| **Microsoft 365** | Graph `getAllTranscripts` (organizer-scoped, delta and change notifications) plus per-meeting transcript content; admin can block with `GraphAccessToTranscriptsDisabled`. Real-time media bots: **C#/.NET on Windows in Azure, developer preview** | V | [getAllTranscripts](https://learn.microsoft.com/en-us/graph/api/onlinemeeting-getalltranscripts), [transcripts GA](https://devblogs.microsoft.com/microsoft365dev/?p=16028), [media bots](https://learn.microsoft.com/microsoftteams/platform/bots/calls-and-meetings/requirements-considerations-application-hosted-media-bots) |
| Google Workspace | Meet REST v2 `conferenceRecords.transcripts.entries` (speaker, text, language, timestamps); **entries deleted 30 days after the meeting**, so ingest promptly | V | [entries.list](https://developers.google.com/workspace/meet/api/reference/rest/v2/conferenceRecords.transcripts.entries/list), [artifacts](https://developers.google.com/meet/api/guides/artifacts) |
| **Zoom RTMS** | Live audio, video and transcript streams from meetings, webinars, Phone and Contact Center; Node, Python and C++ SDKs; GA; billed in credits | V | [RTMS docs](https://developers.zoom.us/docs/rtms/sdk/), [getting started](https://developers.zoom.us/docs/rtms/meetings/getting-started/) |
| Yandex Telemost | REST API (Yandex 360 for Business, OAuth) to create meetings; `is_auto_summarization_enabled` flag; MCP server for past-meeting materials. I did not confirm whether the summary can be retrieved through the API | P | [Telemost API](https://yandex.ru/dev/telemost/doc/ru/), [create](https://yandex.ru/dev/telemost/doc/ru/conference-create) |
| Telegram Bot API | Bots, inline buttons, scheduled pushes; de facto messenger for KZ/CIS management | U (well known, not re-checked) | core.telegram.org/bots/api |
| WhatsApp Business (Cloud API) | Template messages outside the 24h window (paid); fits external follow-ups | U | developers.facebook.com/docs/whatsapp |
| Jira/Confluence | REST create issue/page; Atlassian Remote MCP | U | developer.atlassian.com |
| SAP S/4HANA, Ariba | OData APIs (S/4); Ariba sourcing/contract APIs for negotiation records. Enterprise-only, long sales cycle | U | api.sap.com |

## 2. Routine work to automate (time saved = estimates, unverified)

| Routine | Automation | Est. saving |
|---|---|---|
| Scheduling and agenda | Pull open поручения and the previous протокол into the agenda; create the calendar event (Bitrix/Outlook/Telemost) | 15–30 min per meeting (secretary) |
| Pre-reads | Brief: prior decisions with quotes, overdue items, counterpart history (CRM) | 20–40 min per exec per negotiation |
| **Протокол drafting** | Draft from the transcript in the corporate template (KK/RU/EN) | 45–90 min per meeting; the largest single item |
| **Согласование routing** | Push the draft into 1С:ДО/Documentolog/Directum route; sign with ЭЦП (NCALayer) | Cuts 1–3 days of latency |
| **Поручения → tasks** | Each commitment becomes a task with owner, deadline and source quote (Bitrix/1С/Jira) | 10–20 min per meeting; removes dropped items |
| Reminders and escalation | Telegram/Bitrix bot pings at T-2d, on the due date and when overdue; escalates to the chair | Controller role: hours per week |
| **Отчёты об исполнении** | Weekly execution report generated from task status | 2–4 h per week per office of the CEO |
| Follow-up letters | Draft email/WhatsApp to the counterparty with the agreed points | 15–30 min per negotiation |
| Служебные записки | Draft from the meeting context into a SED template | 20–30 min each |
| CRM update after sales calls | Notes, next step, stage, fields (Bitrix CRM/amo/Kommo) | 5–15 min per call (Gong/Fireflies baseline) |
| State-language translation | Протокол RU↔KK for legal compliance | 1–2 h per document (translator queue) |
| Room/delegation logistics | Rooms, passes, attendee lists from the calendar | 15–30 min per visit |
| Knowledge handover | "What did we commit to company X?" Q&A for a new owner | Days per role change |

## 3. Patterns from embedded AI products

| Product | What drove adoption | Lock-in mechanism |
|---|---|---|
| Gong | Bidirectional CRM sync (Salesforce, HubSpot, Dynamics); "Revenue Graph" ties calls to deals | Data gravity: years of call history linked to pipeline ([ZoomInfo](https://pipeline.zoominfo.com/sales/gong-integrations)) |
| Glean | 275+ connectors that **inherit source permissions** | Connector breadth plus permission fidelity, which is hard to copy ([Sacra](https://sacra.com/chat/h/a60179e9-42b9-4d67-bcd0-4555801aaa8d), [connectors](https://www.glean.com/platform/connectors)) |
| Read.ai / Otter | Bot joins the meeting and mails notes to non-users, an organic loop; founder claims 50k users/day; moved into email and Slack | Distribution through invitees; risk: "added to my meetings without consent" backlash ([TechCrunch](https://techcrunch.com/2024/10/28/read-ai-raises-50m-to-integrate-its-bot-with-slack-email-and-more), [Mixergy](https://mixergy.com/interviews/read-ai-is-adding-50k-users-per-day/), [Sacra](https://sacra.com/chat/h/dc0ac85b-7ca8-414f-971a-54d3d1d6e58d/)) |
| Fireflies | Native CRM field sync plus a Notion page per meeting | Workflow embedding in downstream tools ([integrations](https://fireflies.ai/integrations/all)) |
| Bitrix CoPilot | Default-on inside the suite, summary posted into chat | Bundling; but it lacks cross-system execution tracking and KK, and on-prem has no AI-engine hook |
| YandexGPT in 360/Telemost | Summary bundled in the business tier | Bundling; RU-centric and cloud-only |

**Lessons:** (1) Data gravity comes from linking conversations to **business objects** (deals, поручения, contracts), not from raw transcripts. (2) Write back into the system of record; do not ask users to open a new app. (3) Inherit permissions or enterprises will not let Q&A go live. (4) Invitee-facing artifacts (протокол, follow-up) are the viral loop; in CIS corporates it travels through the протокол рассылка and Telegram, not through a bot in Zoom. (5) Bundled suite AI (CoPilot, YandexGPT) is "good enough" for summaries, so compete on **execution tracking, KK, on-prem and signed протоколы**, which they do not do.

## 4. Top-10 integration priority

| # | Integration | Effort | User-visible workflow | Moat |
|---|---|---|---|---|
| 1 | **Bitrix24** (tasks, chat bot, calendar, CRM activity; marketplace app; works in the коробка via REST/webhooks) | M | Meeting ends → протокол in chat → поручения become Bitrix tasks with quote and deadline → status syncs back | High: commitment ledger lives in our graph and is mirrored in their system; marketplace distribution |
| 2 | **Telegram bot** | S | Personal digest, "my поручения", one-tap done/extend, escalation to chair, ask the company memory | High: daily habit loop |
| 3 | **1С (OData/HTTP services; ДО, ERP)** | L | Протокол → 1С:ДО согласование route; поручения as 1С tasks; read contract/counterparty context | Very high: hardest for rivals; standard KZ/RU enterprise backbone |
| 4 | **NCALayer ЭЦП signing** | S–M | Chair signs the final протокол/служебка in-app; signed record is legally binding | High in KZ: turns memory into the official record |
| 5 | **Documentolog** (API, ready 1C/Bitrix connectors, ЕСЭДО path via DOC24) | M | Send протокол/письмо into SED and to gov bodies; track the registration number | High (KZ): reaches quasi-state and ЕСЭДО without a direct gov integration |
| 6 | **Microsoft 365** (Graph transcripts, Outlook calendar, SharePoint/Teams posting) | M | Auto-ingest Teams transcripts; agenda/pre-read on the invite; minutes to the channel | Medium: table stakes globally; avoid the .NET media bot at first |
| 7 | **Zoom RTMS** (+ Google Meet artifacts) | M | Live KK/RU/EN interpretation and capture without a visible bot; Meet post-hoc ingest within 30 days | Medium: capture breadth |
| 8 | **amoCRM/Kommo** (+ Bitrix CRM in #1) | S | After a sales call: note, next step and task on the lead | Medium: Gong-style deal linkage for SMB |
| 9 | **Jira/Confluence** (or Yandex Tracker/Wiki in RU) | S | Поручения → issues; decisions log page per project | Medium: tech/project orgs |
| 10 | **Yandex 360/Telemost** | S–M | Create meetings with agenda; pull materials (verify summary retrieval via MCP) | Low–medium: RU-market reach |

Deferred: SAP S/4HANA/Ariba (L, enterprise pilots only, U), Directum RX (L, docs not public), WhatsApp Cloud API (S, external follow-ups once #2 lands), direct ЕСЭДО (no public API; go through #5).

**Recommendation:** Ship #1, #2 and #4 in the first quarter. Together they make the protocol-to-execution loop real for a Bitrix-based KZ company in weeks. Start #3 with one design partner, because the 1С connector is the long-term lock-in. Our own MCP server should expose the commitment ledger (decisions, поручения, quotes, status) with permissions inherited from the source system. That makes Glean-style connector fidelity our differentiator rather than a gap.

## Gaps and risks
- Bitrix24 KZ market share: no data found. Bitrix CoPilot auto-task creation: not confirmed. On-prem Bitrix has no `ai.engine.register`, so the integration must be a standalone REST app.
- 1С:ДО Поручение/Протокол objects and Directum RX APIs are unverified; check them against a live base or the ИТС docs.
- Teams real-time media is C#/Windows and in preview; use post-meeting Graph transcripts or RTMS instead.
- Time-saved figures are analyst estimates, not measured. Validate them with pilot time-motion data.
