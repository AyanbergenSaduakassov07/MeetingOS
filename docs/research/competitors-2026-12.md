# MeetingOS competitor research (Dec 2026)

**Bottom line:** Speko and Sayo are one company. Sayo is the consumer live-translation app that Speko Group, Inc. launched on 8 Dec 2026. It is the most direct benchmark found: a desktop app with no bot, 78 languages **including Kazakh, Russian and Uzbek**, voice output, about 0.5–1 s latency, $20/mo. It is a single-user personal translator, though. It saves no transcript and has no minutes, no commitments, no org memory, no audience link and no on-prem option. MeetingOS wins on organisation and record-keeping; Sayo wins on personal, zero-setup, any-app translation. Of everything else surveyed, only Soniox comes close on Kazakh, and nobody combines KK/RU + live translation + memory + on-prem.

---

## 1. Primary benchmarks: Speko and Sayo

### Entity identification
- **Speko**: Speko Group, Inc., San Francisco. [speko.ai](https://speko.ai), [YC profile](https://www.ycombinator.com/companies/speko). This is the voice-AI company, not an unrelated "Speko". Its main business is a voice-model router ("OpenRouter for voice") plus a platform for building AI phone agents. It does not sell a meeting product itself.
- **Sayo**: [sayo.so](https://sayo.so), launched by Speko Group, Inc. on Product Hunt on 8 Dec 2026. [Product Hunt](https://producthunt.com/products/sayo), [ChatGate writeup](https://chatgate.ai/post/sayo). Not the same as "Saydi AI Live Translator" (a Chrome extension from Sota Labs, Vietnam).

### Speko (parent company)
- **Product:** one API key that routes speech-to-text, LLM and text-to-speech calls to the best-measured provider per language. It also offers a phone-agent builder with simulated-caller tests and an AI judge, an MCP server (`mcp.speko.ai`) listed in Claude's directory, and Speko Studio, an audio editor that is "opening soon". It publishes per-language benchmarks at [benchmarks.speko.ai](https://benchmarks.speko.ai) (WER, latency, cost; 40+ STT models).
- **Pricing:** $0.09/min for STT+LLM+TTS on Speko infrastructure, or provider rate plus 5–10% through the router. Plans are $5/$20/$100/mo, and it is still a public preview with no SLA. [speko.ai/pricing](https://speko.ai/pricing)
- **Team and funding:** YC Summer 2026, 4 people. Founder/CEO Beknazar Abdikamalov, previously co-founder/CTO of Hupo (voice AI, $14M raised) and an Amazon engineer. CB Insights lists $500K raised on a convertible note. Founding year conflicts: 2025 per [CB Insights](https://www.cbinsights.com/company/speko), 2026 per YC. Traction it claims itself: "400K+ minutes of calls handled".
- **Why it matters:** Sayo sits on a router that picks the best STT and TTS per language, Kazakh included. Speko can improve Sayo's quality by swapping models without changing the product. It is also heavily MCP-native.

### Sayo (the live meeting translator)
- **How it works:** a **desktop app that captures system audio**. No bot joins, nothing is installed in Zoom, Meet or Teams, and other participants can't see it. It works with Zoom, Meet, Teams, Slack, Discord, WhatsApp, Messenger and Webex, plus YouTube, Twitch, podcasts and Coursera. Turning on the mic translates your own speech too. It is unclear whether the other side hears that translation.
- **Output:** captions overlaid on any app, **plus spoken translation** with the original voice ducked (to 20% by default). Speaker diarization gives **different voices to different speakers**, so two people talking at once both get translated (founder reply on Product Hunt).
- **Languages:** 78, auto-detected. The list on [sayo.so](https://sayo.so) includes **Kazakh, Russian, Uzbek, Mongolian, Azerbaijani and Georgian**.
- **Latency:** 0.5–1 s average and up to 2 s worst case, by region. This is the founder's claim on Product Hunt; I found no independent test.
- **Platforms:** Apple silicon Macs (macOS 14.4+) and Windows 10/11 only. No Intel Mac, Linux, mobile or browser build.
- **Pricing:** free with a daily limit. Pro has a 7-day trial and costs $20/mo per Product Hunt. Usage is metered by audio minutes with "fair limits". The site itself does not print a price.
- **Privacy:** audio goes to third-party AI providers during a session. No recordings or transcripts are stored and audio is not used for training. Per-session records are kept for 30 days. Getting participants' consent is put on the user. [ChatGate summary of ToS and privacy policy](https://chatgate.ai/post/sayo)
- **Complaints and gaps:** launched 5 days ago, so there are no G2 or Reddit reviews yet. Product Hunt comments ask for an **offline mode** (added to the roadmap) and **original + translated captions side by side**. Gaps from the docs:
  - It **keeps no transcript or notes**, so there is no minutes, search, action items or memory.
  - It is single-user: each listener must install it, and there is no audience link or QR.
  - Cloud only, with no on-prem or in-country hosting.
  - No mobile app, so it can't be used in physical rooms.
  - It is consumer-grade: no admin, SSO or org billing found.
  - Its ToS warns against legal, medical or financial use.

### Head-to-head: Sayo / Speko vs MeetingOS

| Dimension | Sayo (Speko) | MeetingOS |
|---|---|---|
| How it captures audio | Desktop system audio, no bot | Records meetings (app capture) plus in-room |
| Live translation | Yes, 78 langs | Yes, EN/RU/KK focus |
| Voice output | **Yes, a different voice per speaker** | Planned |
| Kazakh / Russian | Yes / Yes | Yes / Yes (KK tuned) |
| Latency | 0.5–1 s claimed | Measure and publish ours |
| Audience link / QR for viewers | No (each user installs) | **Yes** |
| Saved transcript / minutes | **No** | **Yes** |
| Commitments across meetings | No | **Yes** |
| Org copilot Q&A | No | **Yes** |
| MCP | Speko platform yes; Sayo app no | **Yes, over meeting data** |
| Self-host / on-prem | No | **Yes** |
| Redaction | n/a (no storage) | **Yes** |
| Platforms | Mac (Apple silicon) and Windows | Web, plus whatever we ship |
| Price | Free daily limit; ~$20/mo | — |
| Funding / team | YC S26, 4 people, ~$500K+ | — |

**Read-across:** don't compete with Sayo on "a personal translator in any app". It has YC backing and a model router behind it. Compete on what it explicitly does not do: shared audience translation, the meeting record, commitments, sovereignty. Copy two of its ideas: ducking the original voice, and a distinct voice per speaker. Expect Speko to add transcripts and notes next; the record is an obvious next step for them.

---

## 2. Broader market sweep

| Product | Live translation | Voice out | KK | On-prem | Memory / commitments | Price |
|---|---|---|---|---|---|---|
| Otter.ai | No | No | No | No | Search + chat | Free / Pro / Business |
| Fireflies.ai | No | No | Transcribe only | No | Yes (multi-meeting chat, task feed) | $10/$19/$39 |
| Fathom | No | No | No (~25–28 langs) | No | Limited | $0–34 |
| tl;dv | No | No | ? | No | Some | $18/$29 |
| Read.ai | No | No | ? | No | Yes (+email and docs) | ? |
| Granola | No | No | No | No | Some | $0/$14/$35+ |
| Krisp / Avoma | No | No | ? | No | Weak / sales CRM | $8–15 / $19–39 |
| Supernormal / MeetGeek / Bluedot / Jamie | No | No | ? | No (EU hosting at most) | Light | ~$10–39 |
| Teams Interpreter | Yes | Yes (own voice) | **No** (9 langs, no RU) | No | Copilot | Needs M365 Copilot; 20 h/user/mo |
| Google Meet Speech Translation | Yes | Yes | ? (63 langs) | No | Notes in configured language only | Workspace Std+; 90 min/meeting |
| Zoom translated captions | Yes | No | Not listed | No | AI Companion | Paid add-on |
| Wordly / Interprefy / KUDO | Yes | Yes | Not listed / ? | No | No | ~$150/h / sales-led |
| Palabra.ai | Yes | Yes (cloning) | ? (60+) | No | No | $150/mo; API $0.04/min |
| DeepL Voice | Yes | Yes (30 langs) | Not listed; RU yes | No | No | Enterprise |
| Maestra Live | Yes | Yes | ? | No | No | $39–49/user/mo, 2 langs, 75 min |
| Timekettle / ElevenLabs RT / Sanas | Yes | Yes | ? | Device / No / No | No | HW / alpha / CC |
| **Soniox App** | Yes | TTS new | **Yes** | No | Per-meeting notes | ~$20/mo; $25/user teams |
| Yandex SpeechKit / Telemost | No live translation found | KK TTS | **Yes** | Yandex 360 on-prem; KZ data center | Telemost summaries | Usage |
| ISSAI (Soyle, Tilmash, TilSync) | Subtitles | Yes | **Yes** | Open models | No | Free |
| AICA (KZ) | No | TTS | **Yes** | ? | No | ? |

Key weaknesses (sources):
- **Otter:** 3–6 languages; transcript turns to gibberish when speakers switch language; billing complaints; Brewer class action (2025). [tldv](https://tldv.io/blog/otter-pricing/), [prospeo](https://prospeo.io/s/otterai-pricing-reviews-pros-and-cons)
- **Fireflies:** misidentified action items; Jira sync can't be filtered. Does list `kk`. [G2](https://g2.com/products/fireflies-ai/reviews?page=2), [Fireflies langs](https://guide.fireflies.ai/articles/2973706448-learn-about-fireflies-supported-languages)
- **Granola:** silent capture failures; consent notices off by default; Chamberlain class action (2026). [anarlog](https://anarlog.so/blog/granola-ai-complaints/)
- **Teams:** 9 languages, 2 per session, Copilot-gated. [MS Learn](https://learn.microsoft.com/en-us/microsoftteams/interpreter-agent-teams)
- **Meet:** 90-minute cap; not in recordings, streams or dial-in; notes only in the configured language. [Google Help](https://support.google.com/meet/answer/16221730), [63-lang post](https://workspaceupdates.googleblog.com/2026/10/real-time-speech-translation-in-google-Meet-expands-to-63-languages-with-automatic-language-detection.html)
- **Wordly:** ~$1,500 per 10 h. [Wordly](https://www.wordly.ai/pricing)
- **Maestra:** 2 langs per session, 75 min. [Maestra](https://live.maestra.ai/pricing)
- **Palabra:** [pricing](https://www.palabra.ai/pricing)
- **Soniox:** [KK translation](https://soniox.com/speech-translation/kazakh), [teams](https://soniox.com/blog/2025-12-09-soniox-app-business)
- **Yandex:** [SpeechKit KZ](https://yandex.cloud/ru/blog/posts/2025/04/speechkit-speechsense-update-2025)
- **ISSAI:** [Tilmash](https://issai.nu.edu.kz/tilmash/), [NU](https://nu.edu.kz/news-en/issai-unveils-kazakhstans-next-generation-of-ai-technologies/)
- **AICA:** [Astana Hub](https://astanahub.com/en/article/kazakhstanskaia-ii-platforma-aica-sozdaet-novyi-rynok-rechevoi-analitiki)
- **KZ data localization** (scope for foreign SaaS is disputed): [Chambers](https://chambers.com/articles/problem-issues-of-personal-data-localization-in-kazakhstan), [trade.gov](https://www.trade.gov/country-commercial-guides/kazakhstan-digital-economy)

---

## 3. Top 8 gaps (pain × feasibility)

1. **KK/RU/EN mixed within a sentence, plus minutes.** Sayo and Soniox translate it but keep no minutes; Western note-takers garble it.
2. **Data residency and on-prem.** Everyone above, Sayo included, is foreign cloud.
3. **Translation for a whole audience in any room or platform via link/QR.** Sayo needs an install per listener; Teams and Meet are locked to their own platforms.
4. **Commitments that carry across meetings.** Nobody tracks promise → deadline → follow-up.
5. **Usage caps and seat pricing:** Teams 20 h, Meet 90 min, Maestra 75 min, Wordly ~$150/h.
6. **Consent and privacy:** class actions against Otter and Granola; Sayo puts consent on the user.
7. **Kazakh voice output inside an org workflow:** Sayo has it for individuals only.
8. **MCP over the org's own meeting memory:** Speko's MCP covers voice tooling, not meeting records.

---

## 4. Feature wishlist (differentiators)

Effort: S < 2 wks, M 2–6 wks, L > 6 wks for a small team. "Lacking" names competitors confirmed or likely to lack the feature.

| # | Feature | Effort | Lacking |
|---|---|---|---|
| 1 | Audience link/QR: live captions in the viewer's chosen language, no install | M (have) | Sayo, Teams, Meet, all note-takers |
| 2 | Audience voice output on the viewer's phone (pick language, earbuds) | M | Sayo (single user), Zoom, note-takers |
| 3 | Distinct TTS voice per speaker, original voice ducked (copy of Sayo) | M | Teams (2 langs), Wordly, MeetingOS today |
| 4 | Bilingual captions (original + translation stacked), requested on Sayo's Product Hunt | S | Sayo, Meet |
| 5 | Code-switch-aware KK↔RU↔EN ASR with a per-utterance language tag | M | Otter, Granola, Meet notes, Teams |
| 6 | Official-format протокол / хаттама minutes (KK+RU), DOCX/PDF export, signature block | S | Everyone |
| 7 | Commitments register: owner, deadline, status, auto-reminders, "raised again in meeting N" | M | Sayo, Soniox, Otter, Granola; Fireflies only partial |
| 8 | Overdue-commitment digest by email or Telegram before the next meeting | S | Everyone |
| 9 | Decision log with links to the transcript timestamp | S | Sayo, most note-takers |
| 10 | Org copilot Q&A over all meetings, with citations | M (have) | Sayo, Soniox, Granola |
| 11 | MCP server exposing meetings, commitments and decisions to the org's own agents | S (have) | Sayo, Fireflies, Otter (closed) |
| 12 | Self-host / air-gapped install (Docker), local ASR (Whisper / ISSAI Turkic) | L (partial) | Everyone except Yandex 360 |
| 13 | KZ-hosted cloud tier (local DC) for orgs without IT staff | M | Everyone except Yandex |
| 14 | PII redaction including names, IIN numbers and phone numbers, before any cloud call | M | Sayo, note-takers |
| 15 | Visible consent banner and spoken announcement in KK/RU/EN, with a consent log | S | Granola (off by default), Sayo (on user) |
| 16 | Per-org glossary / custom vocabulary (ministry names, mining terms) applied to ASR and MT | S | Sayo, Teams, Meet |
| 17 | Offline mode for physical rooms (laptop plus local models), requested on Sayo | L | Sayo, all cloud tools |
| 18 | Physical-room mode: one mic/laptop serves a hall and the audience joins by QR | M | Sayo (personal), Teams/Meet (room HW limits) |
| 19 | Telegram bot: send minutes, query the copilot, get commitment reminders | S | Everyone (KZ/RU users live in Telegram) |
| 20 | Integrations with local tools: Bitrix24, 1C, Kaspi-style e-doc flows, eGov document formats | M | Everyone |
| 21 | Role-based access and per-department spaces (board vs team meetings) | M | Sayo, Granola |
| 22 | Audit trail: who viewed or exported a meeting (for compliance buyers) | S | Most note-takers |
| 23 | Speaker enrolment so names carry across meetings | M | Sayo, Meet |
| 24 | Published latency and WER benchmark for KK/RU (Speko-style transparency) | S | Everyone except Speko and Soniox |
| 25 | Model router: swap ASR/MT/TTS per language (Soniox, Yandex, ISSAI, local) | M | Note-takers (single vendor) |
| 26 | Org-flat or event pricing, no per-minute caps on self-host | S | Teams, Meet, Maestra, Wordly |
| 27 | Post-meeting translated minutes and summary in each attendee's language | S | Sayo, Meet (configured language only) |
| 28 | Meeting prep brief: open commitments and last decisions for these attendees | S | Most |
| 29 | Uzbek/Kyrgyz/Tajik expansion for the Central Asia region | M | Teams; most note-takers |
| 30 | Mobile capture app for in-person meetings | L | Sayo (desktop only) |

---

## 5. Differentiation strategy: 3 wedges

**A. Sovereign meeting minutes (first).** *Target:* KZ government, quasi-state bodies, national companies, banks, universities. *Killer feature:* on-prem KK/RU протокол minutes plus a commitments register with an audit trail (#6, #7, #12, #22). *Why it's hard to copy:* Google, Microsoft and Sayo/Speko are US cloud with no reason to ship air-gapped builds for a small market; Yandex is a procurement risk; ISSAI does research. The moat is trust, local formats and distribution.

**B. Translate any room.** *Target:* forums, conferences, universities and international organisations in Central Asia. *Killer feature:* QR on screen gives the audience KK/RU/EN captions and later voice on their phones, then minutes afterwards (#1, #2, #18). *Why it's hard to copy:* Sayo is personal and needs an install per listener; Teams and Meet are platform-bound and capped; Wordly and KUDO cost ~$150/h and don't list Kazakh.

**C. Org memory with accountability.** *Target:* multilingual mid-market firms and joint ventures in mining, oil and gas, construction and logistics. *Killer feature:* cross-meeting commitments, a copilot and MCP, self-hosted (#7, #10, #11, #28). *Why it's hard to copy:* Fireflies and Read.ai are US cloud and weak on KK; Sayo keeps no record by design (its privacy pitch), so adding memory would contradict its own positioning.

**Recommendation:** lead with A, use B as the demo and lead channel, and expand into C. Watch Speko: if Sayo adds transcripts and team plans, the overlap with C grows quickly.

---
*Unverified or not checked:* Sayo latency (founder claim only); whether Sayo's mic translation reaches the other party; Speko funding beyond $500K; whether Google Meet, Zoom or Wordly support Kazakh; Felo and SaluteSpeech. Many prices come from third-party blogs and conflict with each other.
