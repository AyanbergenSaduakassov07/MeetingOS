# Global Enterprise Meetings & Governance: Process Map, Pains, AI Gaps

**Main finding:** Incumbents handle the single meeting well: transcript, recap and action items inside their own suite. They handle poorly the *governed record across meetings*: decision registers, commitments tracked to closure across meetings and systems, conflicts between what was said and what was signed, counterparty memory, minutes approval, KK/RU/EN negotiation and on-prem deployment. The wedge for a small team is a decision and commitment ledger that cites evidence, not another notetaker.

Legend: **[V]** = checked against the source or a direct quote in search results. **[U]** = secondary or vendor source, not traced to a primary. Department rows are practitioner knowledge of standard practice, not cited data. **[P]**

---

## 1. Department process map [P]

| Dept | Recurring meetings | Artifacts (owner) | Pains | Automation gap |
|---|---|---|---|---|
| Board & Corp Sec | Board and committee meetings (audit, risk, remuneration) 4–10×/yr; AGM | Board pack, agenda, minutes, resolutions, action log, matters-arising (Corp Sec); tools: Diligent, Nasdaq Boardvantage, BoardEffect, Sherpany | ~10 h to draft one set of minutes [U]; legal-grade wording; chair approval loop; 92% of GC100 respondents had no AI in minute-taking [V] | Transcript → minutes in house style, with redlined approval workflow; matters-arising carried between meetings; on-prem (board audio cannot go to US cloud) |
| ExCo / CEO office | Weekly ExCo, QBRs, off-sites | Decision memos, ExCo action log (Chief of Staff, in Excel/PPT) | Decisions re-litigated; 61% say most decision time is used ineffectively (McKinsey) | Decision register with rationale, owner and date; "what did we decide about X, and when" |
| Strategy | Planning cycles, portfolio reviews | Strategy decks, initiative charters | Assumptions from past debates lost | Link decisions to their assumptions; flag when an assumption changes |
| Legal | Deal calls, litigation strategy, contract negotiations | Term sheets, redlines, issues lists (in iManage/NetDocuments, CLM such as Icertis/Ironclad) | Oral concessions not reflected in drafts; privilege concerns about recordings | Check meeting concessions against contract clauses; privilege-aware retention |
| Procurement / tenders | Supplier negotiations, tender committee, QBRs | RFx, negotiation brief, award memo, supplier scorecard (SAP Ariba, Coupa) | ~9% of contract value lost to poor contract management (WorldCC) [V] | Pre-negotiation brief from past calls and contract; tracking of supplier promises after signing |
| Sales / KAM | Account plans, deal reviews, customer QBRs | CRM opportunity notes, mutual action plans (Salesforce, Gong) | Gong is costly and sales-only [U]; multilingual calls handled weakly | Account history across functions (sales + legal + delivery); multilingual deals |
| M&A / BD | Deal team stand-ups, management presentations, IC meetings | NDAs, LOIs, DD trackers, IC memos (VDRs: Datasite, Intralinks) | Q&A and verbal representations scattered | Ledger of verbal reps and commitments per deal; on-prem/air-gapped deployment |
| PMO | Steering committees, weekly status, RAID reviews | RAID log, status reports, change requests (Jira, MS Project, ServiceNow SPM) | Action items logged by hand; RAID log goes stale | Auto-update RAID log from meetings; cross-meeting overdue tracking |
| HR | Talent reviews, ER cases, works-council meetings | Calibration notes, case files | Highly sensitive; consent and retention rules | Redaction, restricted retention, on-prem |
| HSE | Toolbox talks, incident reviews, safety committees | Incident reports, CAPA logs (Enablon, Cority, Intelex) | CAPA closure is a regulatory issue; multilingual field crews | Meeting commitments → CAPA items; KK/RU field briefings |
| Investor Relations | Earnings prep, investor meetings, roadshows | Q&A bank, meeting log (Q4, Irwin, Nasdaq IR Insight) | Reg FD/selective disclosure risk; consistency of messaging | Check statements against prior disclosures; contradiction alerts |
| Government Relations | Ministry and regulator meetings, PSA/subsoil-use negotiations | Meeting notes, commitment registers, stakeholder maps | Interpreted meetings; commitments to the state outlive staff turnover | Bilingual verbatim + commitment register; strongest fit for KK/RU/EN |

---

## 2. Key stats

| Stat | Source | Flag |
|---|---|---|
| Interruptions every 2 min in core hours; 275/day including outside hours; 57–60% of meetings ad hoc; after-8pm meetings +16% YoY; 1/3 of meetings span time zones | [Microsoft WTI 2025 – infinite workday](https://www.microsoft.com/en-us/worklab/work-trend-index/breaking-down-infinite-workday), [WTI annual](https://www.microsoft.com/en-us/worklab/work-trend-index/2025-the-year-the-frontier-firm-is-born) | [V] |
| ~25% of the work week spent searching for information; 2.4B hours/yr lost (Fortune 500) | [Atlassian State of Teams 2025](https://www.atlassian.com/blog/state-of-teams-2025), [Unleash](https://www.unleash.ai/artificial-intelligence/atlassian-ai-could-help-workers-stop-wasting-2-4-billion-hours-searching-for-information-every-year/) | [U]: secondary sources give 25–27% |
| 61% say most of their decision time is used ineffectively; ~$250M of wasted manager wages per Fortune 500 company per year | [McKinsey 2019](https://www.mckinsey.com/capabilities/people-and-organizational-performance/our-insights/decision-making-in-the-age-of-urgency) | [V]; the $ figure is McKinsey's own "thought experiment", and the survey is from 2019 |
| Executives spend ~23 h/week in meetings | [HBR "Stop the Meeting Madness" 2017 via SHRM](https://www.shrm.org/resourcesandtools/hr-topics/employee-relations/pages/fewer-meetings-boost-employee-productivity.aspx) | [V]; the often-quoted "71% unproductive" figure was found in only one German-language summary [U] |
| Unnecessary meetings cost ~$25K per employee per year; large companies ~$101M/yr | [Otter.ai / Rogelberg 2022 (Fortune)](https://fortune.com/2022/09/27/are-business-meetings-useless-survey-remote-work-burnout-zoom/) | [U]: vendor-commissioned |
| $541B/yr lost globally to poor meetings | [Doodle 2019](https://doodle.com/en/resources/research-and-reports-/the-state-of-meetings-2019/) | [U]: vendor, dated |
| Fewer than half of respondents say meeting action points are adequately tracked | [iBabs Global Meeting Survey 2024](https://www.ibabs.com/en/board-management/global-meeting-survey/) | [U]: vendor. The widely quoted "44% of action items never completed" has **no traceable primary study**. Do not cite it. |
| 5.3 h/week waiting for or recreating information; 42% of institutional knowledge is unique to one person; $47M/yr per large US firm | [Panopto/YouGov via HR Dive](https://www.hrdive.com/news/inefficient-knowledge-sharing-costs-large-us-businesses-47m-a-year/527892/) | [U]: vendor model, 2018 |
| ~9% of annual contract value lost to poor contract management (best ~3%, worst 15%+); 11% in procurement after signing | [WorldCC Aug 2025](https://info.worldcc.com/contract-management-aug-2025), [WorldCC/Ironclad](https://www.digitaljournal.com/business/contracts-signed-value-lost-how-businesses-are-leaking-11-of-spend/article) | [V] |
| ~10 h to produce one full set of board minutes | [CGI UK&I, cited by vendor](https://boardintelligence.com/blog/best-practice-meeting-minutes-with-artificial-intelligence) | [U] |
| 92% of GC100 companies had no AI in minute-taking | [HSF Kramer Governance Insights 2025](https://www.hsfkramer.com/insights/reports/2025/governance-insights-2025/embracing-artificial-intelligence-incorporating-ai-in-the-boardroom-and-beyond) | [V] |
| 66% of directors use AI for board work; 22% have AI governance in place | [Diligent What Directors Think 2026, via Diligent blog](https://www.diligent.com/resources/blog/ai-meeting-minutes-generators) | [U] |
| Simultaneous interpreter: $700–1,500/day each, team of 2 per language pair; AAA schedule $1,300–1,450/day | [Languages Unlimited](https://www.languagesunlimited.com/?p=17085), [AAA OptimaJuris 2026](https://www.adr.org/media/n4xb4si3/2026_optimajuris_interpreters.pdf) | [U]: implies ~$1.4–3K per language pair per day plus equipment and travel |
| Copilot: 60% of orgs piloting but 6% planning scale-up; 3% report "significant" value (2024). In 2025, 17% plan large-scale investment | [Computerworld/Gartner 2024](https://www.computerworld.com/article/3542000/microsoft-365-copilot-rollouts-slowed-by-data-security-roi-concerns.html); 2025 figure from a Japanese summary of Gartner ([EnterpriseZine](https://enterprisezine.jp/article/detail/22653)) | 2024 [V]; 2025 [U] |
| 37% of 900+ leaders say on-prem is their main environment, with sovereign cloud the only cloud they use or will use | [IDC Sovereignty InfoBrief (via Microsoft)](https://wwps.microsoft.com/wp-content/uploads/2026/04/IDC_InfoBrief_Sovereignty.pdf) | [U] |

**Missing data:** no credible public study gives negotiation prep time or an action-item completion rate. Primary research is the way to establish these, for example 10 customer interviews or a time study.

---

## 3. Incumbent AI coverage & gaps

| Product | Covers | Documented limits / complaints | Price |
|---|---|---|---|
| **Microsoft 365 Copilot** (Teams recap, Facilitator, Interpreter agent) | Per-meeting recap and action items; Q&A over M365 data via Graph; Interpreter agent for speech-to-speech | Needs transcription on and a licensed user ([tl;dv review](https://tldv.io/blog/honest-review-of-ms-copilot-meeting-notes/)) [U]; quality depends on transcript accuracy (Gartner) [V]; **Interpreter: 9 languages, no KK/RU, bilingual only, not available in ad-hoc meetings, town halls or webinars** ([MS Learn](https://learn.microsoft.com/en-us/microsoftteams/interpreter-agent-teams)) [V]; oversharing through permissions; slow scale-up (above) | Enterprise $30/user/mo [V]; Business $21 (Dec 2025), promo $18 in H2 2026 ([MS](https://www.microsoft.com/en-us/microsoft-365/blog/2025/12/02/microsoft-365-copilot-business-the-future-of-work-for-small-businesses/)) [V]; Interpreter includes 20 h/user/mo [V] |
| **Google Gemini in Workspace** | "Take notes for me" in Meet → Docs; summaries | Meet only; cross-meeting tracking not found in sources | Bundled; Business Standard $12→$14 ([9to5Google](https://9to5google.com/2025/01/15/google-workspace-gemini-price-increase/)) [V] |
| **Zoom AI Companion 3.0** | Notes in Zoom, Teams and Meet; "Cross Meeting Analyst" for recurring topics and unresolved issues; agentic follow-ups | Closest to cross-meeting tracking but **not a governed register** (no approval, evidence chain or audit trail found); cloud only | Included with paid Zoom; Custom AI Companion +$12/user/mo ([Zoom](https://news.zoom.com/ai-companion-3-0-and-zoom-workplace/)) [V]; $10 standalone [U] |
| **Glean** | Enterprise search and agents over 100+ connectors | Search only: indexes what exists, does not create decision or commitment records; opaque pricing; ~100-seat minimum [U] | ~$50–75+/user/mo, quote only ([Glean docs](https://docs.glean.com/glean-enterprise-flex-pricing), [eesel](https://eesel.ai/blog/glean-pricing)) [U] |
| **Gong** | Revenue intelligence: sales call analytics, deal risk, forecasting | Sales-only; bulk-export limits; costly for small teams [U] | ~$1.3–1.6K/user/yr + $5–50K platform fee + onboarding ([Gong](https://gong.io/pricing), [tl;dv](https://tldv.io/blog/gong-pricing/)) [U] |
| **Notion AI** | Meeting notes and Q&A inside Notion | Only useful where Notion is the system of record; few large enterprises use it for governance [P] | Bundled in Business/Enterprise tiers (not re-verified) [U] |
| **Diligent (Smart Minutes, AI Board Member)** | Minute drafts from notes, board materials or transcripts, mapped to agenda items; board pack summaries | Board and committee scope only; enterprise-tier, quote only; 25–40% uplift reported when one customer descoped ([Vendr](https://www.vendr.com/marketplace/diligent)) [U] | ~$48–155K/yr packages ([Enterprise DNA](https://enterprisedna.co/omni/instead-of/diligent-boards/pricing)) [U] |

**Shared gaps across all of them:**
1. Recaps are scoped to one meeting and one suite. No one keeps a *decision or commitment ledger* with owner, deadline, status, source quote and supersession.
2. No reconciliation of meetings against systems of record (contracts in CLM, POs in Ariba/Coupa, tasks in Jira, CAPA in HSE tools).
3. Weak support for KK/RU, and none for KK↔RU↔EN interpretation in negotiations.
4. All are cloud-first. On-prem or air-gapped deployment for boards, government relations, oil and mining, and banks is largely unserved.
5. No minutes approval workflow (draft → secretary → chair → signed) outside board portals.

---

## 4. Top 10 unautomated opportunities (ranked by pain × feasibility for a 3–6 person team)

Score = Pain (1–5) × Feasibility (1–5). [P] = judgment.

| # | Opportunity | Pain | Feas. | Score | Why it fits / incumbent gap |
|---|---|---|---|---|---|
| 1 | **Commitment & action ledger across meetings**: each item has owner, due date, verbatim quote and timestamp; reminders and status chased by email or Teams; overdue rolls into the next agenda | 5 | 5 | 25 | Core of "company memory"; Copilot and Zoom stop at the single-meeting recap. Uses the existing extraction pipeline |
| 2 | **Decision register with supersession**: what was decided, by whom, rationale, and what it replaced; answers "when did we decide X?" | 5 | 4 | 20 | McKinsey decision-waste data; no incumbent keeps a governed register |
| 3 | **KK/RU/EN negotiation mode**: live bilingual transcript and interpretation plus a bilingual commitments summary both sides can confirm | 5 | 4 | 20 | Teams Interpreter lacks KK/RU; human team costs ~$1.4–3K per language pair per day. Strongest moat in CIS and Central Asia |
| 4 | **Minutes drafting + approval workflow**: house template, redlines, chair sign-off, versioned PDF | 4 | 4 | 16 | ~10 h per set of minutes; 92% have no AI here. Outside board level (ExCo, steering committees, tender committees) no portal exists |
| 5 | **Pre-meeting / negotiation brief per counterparty**: past commitments, open issues, prior positions, quotes | 4 | 4 | 16 | Gong does this for sales only; procurement, GR and M&A lack it |
| 6 | **Push to systems of record**: action items → Jira, ServiceNow, Planner; HSE commitments → CAPA | 4 | 4 | 16 | Integration work rather than research; drives adoption ("embedded in process") |
| 7 | **Handover pack on employee exit or role change**: that person's open commitments, decisions owned, counterparties | 4 | 4 | 16 | 42% of knowledge is unique to one person [U]; cheap to build once #1 and #2 exist |
| 8 | **On-prem / sovereign deployment** (local STT + LLM) | 5 | 3 | 15 | Board, government relations, banks, oil and gas; every incumbent is cloud-first. Hardware and ops cost is the feasibility constraint |
| 9 | **Contradiction detector**: meeting statements vs. prior decisions, contract clauses or disclosures | 5 | 3 | 15 | WorldCC ~9% value erosion; IR and legal exposure. Needs retrieval over documents; start with "meeting vs. prior meetings" |
| 10 | **Org-wide Q&A with citations to the moment in a meeting**, permission-aware | 4 | 3 | 12 | Glean indexes documents but not spoken commitments; requires access-control parity |

**Recommended build order:** commitment ledger → decision register → KK/RU/EN negotiation mode → minutes approval → counterparty brief. The ledger and register are the data model everything else reuses. The negotiation mode is the differentiator Microsoft cannot ship quickly for KK. On-prem is a packaging decision: low feasibility score, but often a hard gate in this segment, so plan for it as a premium tier once the pipeline runs on local models.

**Recommended beachhead:** GR, procurement and tender committees in resource-sector companies (oil and gas, mining) operating in KK/RU/EN. All three of interpretation cost, commitment liability and sovereignty pressure hit there at once. Board work is valuable, but Diligent holds the incumbent position.

---

**Not verified or not covered:** Notion AI and Copilot Facilitator details were not re-checked; Teams transcription support for Kazakh was not confirmed either way (Interpreter definitely excludes it); the interpreter rate is vendor-sourced; Glean and Gong prices are third-party estimates.
