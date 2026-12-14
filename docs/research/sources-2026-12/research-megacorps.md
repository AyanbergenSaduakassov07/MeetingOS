# Mega-org corporate management: where AI should go after meetings

**Bottom line.** The biggest organizations have plenty of systems that store transactions (ERP), plans (EPM), risks (GRC) and documents (board portals, CLM). They have no system that stores **why a decision was made, who committed to what, and whether that still holds**. That record lives in meetings, email and people's heads, and it is lost when staff rotate, deals close or integrations start. Horizontal AI (Copilot, Glean, in-house chat tools) is spreading fast but returns little: 56% of CEOs report no revenue or cost benefit, and only 13% of CIOs report significant value. The money is moving toward systems that keep context and plug into workflows. A product built on a decisions-and-commitments record fits that gap. The best next steps are **investment committee memory** (sovereign wealth funds and private equity), **board and committee decision audit** (corporate secretary) and **regulatory and contract commitment tracking** (general counsel).

---

## 1. Problem map

| Problem | Evidence (named orgs / surveys) | Current systems | Why still unsolved | AI opportunity |
|---|---|---|---|---|
| Bureaucracy and slow decisions | Dimon, JPMorgan letter (Apr 2025): bureaucracy is a "disease". He criticizes people multitasking in meetings and tells staff "do not stay in your lane". In 2026 he names withholding information as a sign of bureaucracy. Microsoft WTI 2025: an interruption every ~2 min, 275 per day; 60% of meetings ad hoc; meetings after 8pm up 16% | Email, Teams/Zoom, workflow tools (ServiceNow) | Decision rights and status sit in threads, not systems. No one can see who is blocking a decision | Decision queue: what is pending, whose turn it is, how long it has waited |
| Silos and knowledge loss | Firms built their own knowledge tools: McKinsey Lilli (>75% monthly use, ~500k prompts/mo, but "more work to do to boost regular engagement"), JPMorgan LLM Suite (~200k users, ~1–2 h/week saved), NBIM Claude (20% time saved on assisted tasks). Glean reached $200M ARR in Dec 2025 and reportedly $300M in 2026 | SharePoint, Confluence, Glean, Copilot | Search finds documents, not decisions. Meetings and verbal agreements are never indexed. Rotation and exits erase the context | Decision and commitment graph with verbatim quotes, searchable across teams |
| Strategy-to-execution gap | EIU/Marakon: firms reach ~63% of the value their strategies promise (older study). PMI: 56% of initiatives meet their goals. Atlassian (vendor): 11% link work to strategy in a live system | OKR tools, Anaplan/OneStream, PowerPoint, PMO trackers | KPIs are tracked but the **commitments** behind them are not. Status reports are written by hand and lag reality | Link each strategic decision to the commitments it created and the evidence they were done |
| Decision accountability | McKinsey State of AI 2025/26: only ~6% are "high performers". These firms are ~3x more likely to redesign workflows; EBIT impact is flat at 37–39% of firms | Minutes (Word), board portals, Jira | Minutes summarize and drop dissent, conditions and owners. Nothing traces a decision forward to its outcome | Decision log with owner, conditions and due date, then an outcome review ("did it work?") |
| Board and governance oversight | Deloitte 2025: 66% of boards say they lack AI knowledge; 31% have no AI on the agenda. NACD 2025: 27% have AI in committee charters. Mubadala added an AI "co-pilot" to its investment committee in 2025 | Diligent, Nasdaq Boardvantage, OnBoard | Portals distribute board packs. They do not track whether actions were done or whether management delivered what it promised | Board resolution and action tracker; check "management said X in Q1" against what happened |
| Investment committee and portfolio monitoring | Mubadala "Super Brain" / Maia (2025–26): used to test assumptions, build investment cases and give early warnings. Mubadala made 40 deals in 2025. Aladdin Copilot and eFront Copilot (BlackRock) | Aladdin, eFront, DealCloud, Excel memos | Investment theses, conditions and covenants live in memos and IC minutes and are not linked to monitoring data. Thesis drift goes unnoticed | IC memory: thesis, conditions and dissent, each with a quote, checked against quarterly data |
| Risk and compliance load | JPMorgan added ~$4B and 5,000 staff for risk and compliance in 2013 (historical). Regulators expect firms to show **what they committed to** | Archer, ServiceNow GRC, MetricStream | GRC stores controls, not the commitments made verbally in regulator meetings or remediation calls | Register of commitments made to regulators, with source quote, deadline and evidence |
| Contract value leakage | WorldCC: ~9% of revenue lost to poor contract management (8.6% in 2023, 9–10% in 2026, up to 11% in an Ironclad study) | Icertis, Ironclad, SAP Ariba | CLM holds the signed text. Negotiation promises and side agreements made after signing stay in meetings | Check contracts against what was said in meetings; flag obligations nobody owns |
| M&A integration | Bain: 83% of failed acquisitions blamed on integration (2023 survey). Large deals take 36+ months to integrate. 2025 M&A value $4.9T (+40%) | Integration Management Office trackers, Excel, consultants | Synergy commitments and Day-1 decisions scatter across hundreds of workstream meetings, and consultants take the context with them when they leave | Integration decision log and synergy commitment tracker |
| ERP and system modernization | S/4HANA: >60% of projects overrun budget or schedule (Horváth). 34% have finished migrating. 18% say they will miss the 2027 deadline (SAPinsider 2026) | SAP, Oracle, system integrators | Programs run for years with decision churn; design decisions get re-argued | Design-decision registry for large programs |
| ESG and regulatory reporting | CSRD cost €150k–1M per company (Draghi, 2024). The EU Omnibus (2025) aims to cut burden 25% | Workiva, Sphera, spreadsheets | The narrative and evidence trail come from interviews and meetings | Evidence trail: who confirmed which figure, and when |
| Cross-border, multilingual operations | Gulf SWFs, Aramco, Tata and Samsung run Arabic/English, Korean/English and other mixed-language teams. Aramco built Metabrain (250B params, trained on 90 years of data) | Human interpreters, machine translation | Mixed-language meetings lose nuance; minutes come out in one language only | Live interpretation plus a quote-level record kept in both languages |
| Data sovereignty and leaks | Samsung banned generative AI in May 2023 after staff pasted code and a whole meeting into ChatGPT. Aramco and Mubadala build models in-house | Private cloud, DLP tools | Cloud copilots conflict with sovereignty rules in the Gulf and Central Asia, at national oil companies and in defense | On-prem / sovereign deployment is a requirement to be considered at all |

---

## 2. What leaders say they want from AI

- **Returns, not pilots.** PwC CEO Survey 2026 (4,454 CEOs): 56% see neither revenue nor cost gains; 12% see both. Gartner (Oct 2026, 2,002 CIOs): 13% report significant value. Gartner's 2026 advice is to move "from experimentation to measurable outcomes".
- **Systems that learn and keep context.** MIT NANDA, *GenAI Divide* 2025: ~95% of pilots show no P&L impact. The main cause is the "learning gap": "most GenAI systems do not retain feedback, adapt to context, or improve over time". Buying from specialist vendors succeeds about 2x more often than building in-house (press summaries; the primary report was not read; **unverified details**).
- **Workflow redesign, not add-on assistants.** McKinsey: high performers are ~3x more likely to redesign workflows. 23% of firms are scaling agents somewhere. PwC: CEOs who see both gains have embedded AI "in strategic decision-making".
- **Agents, with a warning.** Gartner: >40% of agentic projects will be cancelled by 2027 because of cost, unclear value or weak risk controls. It also flags "agent washing" (vendors relabeling old tools as agents; ~130 vendors offer real agents).
- **Decision support at the top.** Mubadala put an AI member on its investment committee and built "Super Brain". The CEO said AI would be "fully ingrained" in everything the fund does by end-2025. Deloitte: boards' own AI use is mostly administrative.
- **Measurable time savings for everyone.** JPMorgan (1–2 h/week), NBIM (20%), Morgan Stanley Debrief (~30 min per meeting, notes saved to Salesforce). Microsoft has ~15M paid M365 Copilot seats, about 3% of its base, and seats are reportedly used 20–30% weekly. Broad copilots are spreading slowly.
- **Spend is growing anyway.** Menlo: enterprise generative AI spend was $37B in 2025 (3.2x year on year), with ~$19B on applications. BCG: frontline regular use reached 74% in 2026 (51% in 2025).

---

## 3. What remains weak or not automated

1. **The space between systems.** ERP, EPM, GRC, CLM and board portals each hold one slice. None holds the decision, its reasons and its follow-through. This is the main gap.
2. **Turning talk into obligations.** Promises to regulators, counterparties, boards and portfolio companies are made aloud and recorded in prose, if at all.
3. **Checking outcomes.** No system asks whether a decision achieved what was promised. Strategy reviews rely on self-reported status.
4. **Learning across the organization.** Copilots answer one person's question. They do not build up institutional memory (the MIT "learning gap").
5. **Sovereign, multilingual AI.** Non-English governance (KK/RU/AR) is poorly served by US SaaS, and data-residency rules block cloud copilots.

Why pilots fail, combined from the sources above: they do not keep context, they do not plug into existing systems, their value is unclear, governance and risk controls are weak, and budgets skew toward sales and marketing while back-office ROI is higher.

---

## 4. Top 10 opportunities (ranked by pain × fit × feasibility, each scored 1–5)

| # | Opportunity | Buyer | Pain | Fit | Feas. | Score | Why |
|---|---|---|---|---|---|---|---|
| 1 | **Investment committee memory**: thesis, conditions and dissent with quotes, checked against portfolio KPIs | CIO (investments) / head of IC secretariat at SWFs and PE (Mubadala, ADQ, PIF, Samruk-Kazyna, KIA) | 5 | 5 | 4 | 100 | Mubadala's spend shows the demand. The IC is a meeting, so the product works as is. Sovereign on-prem is required |
| 2 | **Board and committee decision audit**: resolutions → actions → evidence of completion | Corporate secretary, GC | 4 | 5 | 4 | 80 | Board portals stop at distributing packs. Fits the quote-level record already built |
| 3 | **Regulatory commitment register** (from regulator meetings, remediation calls, licence conditions) | GC / chief compliance officer | 5 | 4 | 4 | 80 | Costly to miss; GRC tools do not capture verbal commitments |
| 4 | **Strategy execution tracker**: link strategic decisions to their commitments and status, with automatic status reports | COO / chief of staff / strategy office | 5 | 4 | 3 | 60 | Largest pain, but OKR and EPM vendors compete and it needs ERP/EPM integrations |
| 5 | **Contract vs. meeting consistency** (promises made in negotiation vs. signed terms vs. delivery) | GC / CPO | 4 | 5 | 3 | 60 | ~9% value leakage. Requires reading CLM data (Icertis/Ironclad API) |
| 6 | **M&A / PMI decision log and synergy commitments** | Corp dev / IMO lead / CFO | 4 | 4 | 3 | 48 | Sold per deal with a clear budget. Fewer, lumpier deals |
| 7 | **Government and stakeholder relations memory** (ministry meetings, MoUs, promises made to officials) | CEO office / GR director | 4 | 5 | 4 | 80* | *Strong fit in Kazakhstan, Central Asia and the Gulf, where multilingual KK/RU/EN is a real advantage. Harder to sell in the US/EU |
| 8 | **Large-program design-decision registry** (S/4HANA, megaprojects) | CIO / program director | 4 | 3 | 3 | 36 | Real pain; buyers are system integrators. Usable as a channel |
| 9 | **Leadership-team operating cadence** (QBR, executive committee: pre-reads, pending decisions, overdue commitments) | Chief of staff | 3 | 5 | 5 | 75 | Cheapest way in; leads into #4 |
| 10 | **ESG and disclosure evidence trail** | CFO / CSO | 3 | 3 | 3 | 27 | Shrinking after the Omnibus; Workiva owns the space |

Re-sorted by score: **IC memory (100) → board audit (80) → regulatory commitments (80) → GR memory (80, regional) → executive cadence (75) → strategy execution (60) → contract consistency (60) → M&A (48) → program registry (36) → ESG (27).**

**Recommendation:** lead with **executive cadence (#9)** to get in the door, and sell **IC memory (#1)** to sovereign funds and holdings in Kazakhstan and the Gulf as the high-value wedge. Both run on the existing engine with almost no new integrations.

---

## 5. Expansion path: from meeting tool to enterprise decision system

1. **Today, meeting record:** transcripts, live interpretation, decisions and commitments with verbatim quotes, org Q&A, MCP, on-prem.
2. **Executive and committee layer (0–6 months):** typed decision objects (decision, condition, dissent, owner, due date, linked evidence). Templates for executive committee, IC and board. Packs that list pending decisions. Buyer: chief of staff / corporate secretary.
3. **Commitment register (6–12 months):** take in email and documents, not just meetings. Separate registers for regulatory, contractual and government commitments. Owner reminders and escalation. Buyers: GC, CCO.
4. **Outcome loop (12–18 months):** read-only connectors (MCP) to ERP/EPM/BI (SAP, OneStream, Anaplan, Power BI), Aladdin/eFront/DealCloud, CLM. Compare what was decided with what happened, and flag drift. Buyers: CFO, COO, chief investment officer.
5. **Decision intelligence (18+ months):** precedent search ("last 5 times we approved a deal like this, what happened?"), checks that a decision followed policy, an audit trail for agents (every agent action tied to a human decision with a quote). Positioning: **the system of record for decisions**, alongside ERP for transactions and CRM for customers.

**Defensibility:** a quote-backed history of decisions builds up over time and is hard to move, which addresses the MIT "learning gap". On-prem and KK/RU/EN/AR multilingual support exclude US copilots from sovereign buyers. MCP lets the product feed Copilot, Glean or in-house LLMs (LLM Suite and similar) instead of competing with them.

**Risks:** Microsoft (Teams Premium / Copilot Facilitator), Diligent's AI features and Glean can each add "decision extraction". The defence is a commitment register that follows items through to outcomes, plus sovereign deployment. Long enterprise sales cycles mean the first logos should be state holdings and funds in the region.

---

## Sources
- MIT NANDA GenAI Divide (press): https://finance.yahoo.com/news/mit-report-95-generative-ai-105412686.html (Fortune syndication; primary report **unverified**) · https://campustechnology.com/articles/2025/08/26/mit-report-most-organizations-see-no-business-return-on-gen-ai-investments.aspx
- McKinsey State of AI 2025/2026: https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai
- Gartner agentic 40%: https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027 · CIO 13%: https://www.gartner.com/en/newsroom/press-releases/2026-10-19-gartner-survey-finds-only-13-percent-of-cios-say-their-enterprise-has-realized-significant-or-transformational-value-from-ai
- PwC CEO Survey 2026: https://www.pwc.com/gx/en/news-room/press-releases/2026/pwc-2026-global-ceo-survey.html · https://www.theregister.com/2026/01/20/pwc_ai_ceo_survey/
- Dimon letters: https://www.jpmorganchase.com/ir/annual-report/2024/ar-ceo-letters · https://fortune.com/2025/04/07/jamie-dimon-management-tips-mistakes-advice-annual-letter/ · https://fortune.com/2026/04/29/jpmorgan-ceo-jamie-dimon-bureaucracy-managers/
- JPMorgan LLM Suite: https://www.americanbanker.com/news/how-jpmorganchase-democratized-employee-access-to-gen-ai (year of 200k figure **unverified**)
- Morgan Stanley Debrief: https://www.morganstanley.com/press-releases/ai-at-morgan-stanley-debrief-launch (30 min/meeting = pilot anecdote)
- NBIM: https://claude.com/customers/nbim (213k hours claim **unverified**)
- McKinsey Lilli: https://www.mckinsey.com/capabilities/tech-and-ai/how-we-help-clients/rewiring-the-way-mckinsey-works-with-lilli
- Aramco Metabrain: https://agbi.com/ai/2024/03/aramco-launches-world-first-industrial-ai-model · https://singapore.aramco.com/en/news-media/news/2025/remarks-by-ahmad-al-khowaiter-at-leap-2025
- Mubadala: https://www.thenationalnews.com/future/technology/2024/12/06/mubadala-to-have-an-ai-member-on-its-investment-committee-in-2025 · https://www.thenationalnews.com/future/technology/2026/12/08/abu-dhabis-mubadala-developing-ai-super-brain-to-boost-decision-making · https://www.mubadala.com/en/news/ai-to-revolutionize-investment-strategies-mubadala-and-mgx-report
- BlackRock Aladdin/eFront Copilot: https://www.waterstechnology.com/trading-tech/7951617/blackrock-developing-ai-copilots-for-aladdin · Fink 2025 letter: https://www.blackrock.com/corporate/investor-relations/2025-larry-fink-annual-chairmans-letter
- Microsoft WTI 2025: https://www.microsoft.com/en-us/worklab/work-trend-index/2025-the-year-the-frontier-firm-is-born · Copilot seats: https://www.computerworld.com/article/4124591/microsoft-touts-m365-copilot-momentum-claims-15m-paid-users.html (20–30% weekly usage = secondary, **unverified**)
- BCG AI at Work: https://www.bcg.com/publications/2025/ai-at-work-momentum-builds-but-gaps-remain · https://www.bcg.com/press/3june2026-ai-reshaping-jobs-faster-than-companies-reshaping-work
- Menlo $37B: https://menlovc.com/perspective/2025-the-state-of-generative-ai-in-the-enterprise/
- Glean ARR: https://glean.com/press/glean-surpasses-200m-in-arr-for-enterprise-ai-doubling-revenue-in-nine-months
- Board AI: https://www.deloitte.com/global/en/issues/trust/progress-on-ai-in-the-boardroom-but-room-to-accelerate.html · https://www.nacdonline.org/all-governance/governance-resources/governance-surveys/surveys-benchmarking/2025-public-company-board-practices--oversight-survey/2025-board-practices-oversight-ai
- Strategy execution (older/vendor): https://www.pmi.org/learning/thought-leadership/pulse/the-high-cost-of-low-performance-2014 · https://www.atlassian.com/blog/focus/evolution-of-spm-report
- S/4HANA: https://www.horvath-partners.com/en/press/detail/study-shows-sap-s-4hana-transformations-rarely-go-as-planned-60-percent-exceed-budget-and-schedule-two-thirds-dissatisfied-with-result-quality · https://sapinsider.org/blogs/sap-s4hana-erp-migration-trends-2026/
- WorldCC contract erosion: https://info.worldcc.com/contract-management-aug-2025 · https://ironcladapp.com/resources/articles/key-takeaways-from-the-roi-of-contracting-excellence-2026-report
- Bain M&A: https://bain.com/insights/10-steps-to-successful-ma-integration · https://www.bain.com/insights/looking-ahead-m-and-a-report-2026/
- CSRD/Omnibus: https://finance.ec.europa.eu/news/omnibus-package-2025-04-01_en
- Samsung ban: https://fortune.com/2023/05/02/samsung-bans-employee-use-chatgpt-data-leak/
- JPMorgan compliance spend (2013, historical): https://www.financial-planning.com/news/dimon-tells-jpmorgan-staff-to-brace-for-more-regulatory-woes

**Not covered / unverified:** ADQ and PIF internal AI programs (nothing public found); ExxonMobil, Shell, Chevron, Siemens and Tata internal management AI (not searched in depth); the opportunity scores in §4 are analyst judgment, not measured data.
