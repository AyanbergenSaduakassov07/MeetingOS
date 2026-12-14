# Company-memory assistant: Kazakhstan and Central Asia market research (Dec 2026)

## Bottom line
1. **The pain comes from the top.** The President has criticized "formal execution of my поручения", "endless meetings" and "report for the sake of report" (2022, again Feb 2026); a government debureaucratization meeting followed on 10 Dec 2026. Buyer vocabulary: *протокольные поручения, контроль исполнения, исполнительская дисциплина*.
2. **The wedge is "meeting → protocol → поручение → control card", not translation.** Today a secretary writes the protocol and the канцелярия types поручения into the EDMS (ЕСЭДО for government, Documentolog/Directum/1C for companies).
3. **The moat is regulatory.** Data must stay in the country, the national messenger Aitu is mandatory for official chats, the AI Law has been in force since Jan 2026, government-IS requirements (ЕТ ИКТ/ИБ, Resolution 832) bind the quasi-public sector, and Samruk-Kazyna gives procurement priority to Astana Hub residents (from Sept 2026). Foreign SaaS (Otter, Fireflies, Copilot cloud) and Russian clouds (Yandex, after the Oct 2026 outage and inspections) are exposed.
4. **The main incumbent threat is Documentolog (d8n.ai).** It already runs Samruk-Kazyna's EDMS and lists "managing working meetings, protocols, control of decisions" as a module. Samruk also runs its own AlemLLM agents (SKAI "digital board member"). **Integrate with them; do not compete head-on.**
5. **Best first route:** become an Astana Hub resident → get on the Samruk-Kazyna priority IT registry → run a paid pilot at one portfolio company's management-board (правление) secretariat → build a Documentolog/ЕСЭДО connector.

---

## 1. Organization landscape

| Organization | Sector | Governance / meeting practice | Systems used | Languages | Likely pain |
|---|---|---|---|---|---|
| Samruk-Kazyna (fund HQ) | Sovereign holding | Board (СД), правление, committees. Протоколы contain поручения tables (owner, deadline), linked to KPI cards [1] | Documentolog EDMS since 2017, with ВНД, archive, and a meetings/protocols module planned [2]; SAP via SK Business Service (22–25 group cos) [3]; SKAI on AlemLLM since Sept 2025, attended 6 board meetings [4] | KK/RU, EN for investors | Cascading поручения to ~20 portfolio cos; tracking presidential поручения |
| KazMunayGas | Oil & gas | Правление/СД, committees, corporate secretary | SAP → S/4HANA migration [3]; EDMS not confirmed (unverified) | KK/RU/EN, plus partner JVs | Many JVs, many committees |
| KTZ, KEGOC, Samruk-Energy, QazaqGaz, Kazakhtelecom, Air Astana | Infrastructure/utility | Same Samruk corporate-governance code. Committee secretaries write minutes within 1 day and make semi-annual execution certificates [5] | SAP (group licence); Documentolog at Samruk-Energy [6] | KK/RU (Air Astana EN) | Manual "справка об исполнении решений" [5] |
| Kazatomprom | Uranium | Listed (LSE/AIX), with an independent-director board | Documentolog per vendor blog (unverified) [6] | KK/RU/EN, plus Chinese/French JV partners | Board materials in EN and RU |
| Baiterek, KazakhInvest | Development finance / investment promotion | Quasi-public, government-style канцелярия | Documentolog listed client (Baiterek) [6] | KK/RU, EN/CN/TR for investors | Tracking follow-ups on investor agreements (President: "$75B of agreements, activity fades after the visit") [7] |
| Ministries, akimats | Government | Аппаратные совещания, протокольные поручения, control by Аппарат/канцелярия; ЕСЭДО "контроль исполнения" incl. AP/PM поручения [8] | ЕСЭДО, ЭЦП/NCALayer, Aitu messenger [9], national AI platform (GPT for civil servants, 15k users) [10] | KK required for acts, RU allowed [11] | 400+ AP remarks on poor execution in 2022 [12]; PM criticizing regional discipline (Aug 2026) [13] |
| Halyk, Kaspi, Freedom | Banking/fintech | Bank board/правление under ARDFM rules | Halyk uses MS Copilot internally and an AI centre for document flow [14]; Kaspi/Freedom internal AI not found | RU/KK/EN | Strict IS rules; build-not-buy culture (Kaspi) |
| ERG, Kazakhmys/KAZ Minerals, BI Group, Magnum | Private industrial/retail | Private holdings; ERG has its own shared-service IT (BTS) | 1C/SAP, Bitrix24 common (unverified per company) | RU dominant, CN partners (ERG) | Site/HQ coordination |
| TCO, KPO, NCOC | Oil JVs (Chevron, Eni/Shell, consortium) | Western-style governance, shareholder committees | Chevron/Shell corporate stacks (Microsoft) | EN working language plus RU/KK; interpreters common (not verified via tenders) [15] | Bilingual minutes; Kazakhstani-content pressure (TCO 71% local) [15] |
| Uzbekneftegaz, NMMC, Almalyk MMC, UzAuto | Uzbek SOEs | Similar Soviet-legacy протокол culture | AMMC: digital control centre, ERP → domestic software [16]; 32 mining AI projects 2026–30 [16] | UZ required in state bodies (1995 law, 2025–26 program) [17]; RU still used | Uzbek-language compliance; KK/RU-only models do not cover it |
| Kyrgyzstan gov / Azerbaijan SOCAR | Gov / O&G | KG: fully electronic gov EDMS since Jul 2025 [18]; SOCAR: nothing found | Tunduk, Infodocs (3,070 orgs) [18] | KY/RU; AZ/EN/RU | Small budgets; low priority |

---

## 2. Regulatory constraints that create a moat

| Constraint | What it means for us | Source |
|---|---|---|
| **Personal Data Law art. 12** (in force after the Digital Code of 12 Jul 2026; amendments from 25 Aug 2026) | Voice recordings and transcripts of employees are personal data and must sit in a KZ database. Foreign meeting SaaS fails this. | [19][20] |
| **Digital Code (Jul 2026)** | Extra limits on cross-border transfer of "digital data products", including processing results | [20] |
| **AI Law No. 230-VIII** (signed 17 Nov 2025, effective 18 Jan 2026) | Owner/holder risk duties, labelling of AI output, right to an explanation. Our AI protocols must be marked as AI-drafted and need a human approval step. | [21] |
| **ЕТ ИКТ/ИБ, Gov. Resolution 832** | Binding on government bodies, the quasi-public sector, critical ICT owners, and systems integrated with government IS. Implies a KZ data centre or on-prem setup, IS audit, and attestation. | [22] |
| **Aitu mandatory for official chats** (gov and quasi-public, from Sept 2025) | Shows the state forcing a domestic tool. An Aitu bot or integration is a credible channel. | [9] |
| **Yandex outage plus inspections (Oct–Nov 2026)** | Russian cloud tools (Telemost/Yandex 360, SberJazz) carry political and data risk | [23] |
| **Law on Languages (amended 2025)** | Government acts are adopted in Kazakh. Written transactions must be in Kazakh and Russian. "Authentic translation" became a defined term (Mar 2025). Labour norms for translation time exist (2024). | [11][24] |
| **ЭЦП/NCALayer, ЕСЭДО** | Protocols are legally valid only once signed and registered. We must export to the EDMS, not replace it. | [8] |
| **ARDFM bank IS requirements** (replaced NB Resolution 48) | Banks need on-prem or a local cloud. The exact cross-border cloud rule was not verified. | [25] |
| **Samruk-Kazyna procurement (Sept 2026 change)** | Fast price-request purchases from Astana Hub residents on the priority registry; trusted-software registry purchases within 6 days via SKSTORE | [26] |

---

## 3. Top 10 local pains (with sources)

1. **"Formal execution" of поручения**, deadlines repeatedly moved, and 400+ AP remarks in one year. The PM's канцелярия "only forwards and duplicates reports" [12].
2. **Signed deals fade after the meeting.** Tokayev in Feb 2026: activity after high-level talks "сводится на нет". He demands clear deadlines with control of execution [7].
3. **Endless meetings and approvals.** "Бітпейтін жиналыстар, құжатты келісу жұмысы" (endless meetings and document approvals) take too much time [27]. "Endless inter-agency approvals" must stop [7].
4. **Reports for the sake of reports.** "Отчет ради отчета и контроль ради контроля" (2022) [28]. "Imitation of activity for reporting" (Feb 2026) [29].
5. **Government debureaucratization push, Dec 2026.** Multi-step approvals and duplicate reporting are still present. Officials warned against "new reports under the guise of debureaucratization" [30].
6. **Weak regional execution discipline.** The PM flagged it in Aug 2026 [13]. Akims hold аппаратные совещания specifically on протокольные поручения [31].
7. **Russian-first drafting, then poor Kazakh translation** that distorts meaning. Translation volume is growing 17.5%/yr (~KZT 40B in 2025) [24][32].
8. **Mixed KK/RU speech breaks transcription.** There is a shortage of accurate Kazakh models [33].
9. **AI pilots don't scale.** Chat-bot pilots fail to become working assistants (Astana Hub practitioner post) [34]. The state is training managers in "AI Governance 500" [10].
10. **Fragmented governance tooling.** Board, правление and committee work happened "in different tools", and exchange with subsidiaries went on paper (Samruk-Kazyna before Documentolog) [2]. Committee secretaries compile execution certificates by hand [5].

---

## 4. Competitors and adjacent players

| Player | What it does | Threat |
|---|---|---|
| **Documentolog / d8n.ai** | Dominant local EDMS (self-reported 130k orgs; Samruk-Kazyna, Baiterek, Samruk-Energy); AI.sulu summaries; d8n.ai GA Feb 2026; KZ hosting [2][6][35] | **Highest**: owns the control card. Partner first. |
| Samruk SKAI / AlemLLM | In-house board agent over decisions since 2008, plus ВНД/legal agents [4][36] | High at HQ; we can feed it meeting capture |
| MinAI national AI platform, 50 gov agents by end-2026 | GPT for civil servants [10] | Free state tool in gov segment |
| ISSAI: Soyle, Tilmash, TilSync | KK/RU/EN/TR/UZ MT; real-time event subtitles; KZ-hosted [37] | Medium; possible ASR/MT partner |
| AICA (Astana Hub) | Mixed RU/KK call analytics; "AI secretary" planned [38] | Medium |
| Bitrix24 CoPilot | On-prem CoPilot; KK portal beta; 44% of KZ users use AI [39] | Medium, private mid-market |
| Directum QAZ, 1C:Документооборот | EDMS with ЕСЭДО via certified buses [40] | Integration targets |
| Telemost / SberJazz / Kontur.Tolk | Russian tools; Kontur already ships AI protocols and поручения [41] | Feature parity, but KZ data/political barrier |
| Microsoft Copilot/Teams | Halyk, JVs [14] | High at JVs and banks |

---

## 5. Go-to-market notes

**Who buys**
- **Champion:** corporate secretary (board level) or the head of the канцелярия / Аппарат правления (management level). They own protocols and контроль исполнения.
- **Budget owner:** CDO/CIO. Samruk has a unified IT standard and a group-wide digital-maturity assessment (2025) [4].
- **Gatekeeper:** the information security department (DIB), against ЕТ ИКТ/ИБ.
- **Government:** the Аппарат of a ministry or akimat. Procurement goes via goszakup, and there is a direct overlap with the state's own AI platform. Treat government as segment two.

**Procurement path**
1. Get Astana Hub residency → apply to the special registry → get into the Samruk priority list (the IT Expert Council approves the list) [26].
2. Alternatively, the trusted-software registry → SKSTORE purchase within 6 working days [26].
3. Goszakup (public procurement law, amended 2025–26) for ministries and akimats. Slow, price-driven.
4. Private and JV buyers: direct sale, through the IS review and the vendor-registration portal (TCO local-content team) [15].

**Pilot route (recommended)**
- **Target:** правление secretariat of one mid-size Samruk portfolio company (Samruk-Energy, KEGOC or QazaqGaz): formal protocol culture [5], fewer foreign-cloud ties than JVs, and a win spreads to sister companies via the fund's IT council.
- **Scope (8–12 weeks):** KK/RU meetings → bilingual draft протокол → поручения table (owner, deadline, quote/timestamp) → control cards in Documentolog/1C → weekly overdue digest (email/Aitu).
- **Deployment:** on-prem or QazCloud/Kazakhtelecom DC; KZ-hosted LLM option (AlemLLM/KazLLM) for IS review.
- **Metrics:** % поручения with owner+deadline within 24h, overdue rate, secretary hours saved.
- **Second wave:** JVs (EN↔RU/KK live interpretation, bilingual minutes; premium). Uzbekistan needs Uzbek ASR (gap today).

---

## Unverified or open items
EDMS vendor at KMG/KTZ/Kazatomprom (vendor blog only); JV interpreter tenders/language policy; exact ARDFM cloud rule; AI-law labelling bylaws; 2026 state AI budget (MinAI budget under revision [10]); SOCAR AI; which "AICA" issued the Jan 2026 release.

## Sources
1. https://prg.kz/document/?doc_id=39879744
2. https://d8n.kz/ru/clients/samruk-kazyna/
3. https://sk.kz/ar2024/en/shared-service-center.html ; https://ar2024.kmg.kz/en/strategic-report/ensuring-sustainable-development/digitalization-and-syber-security
4. https://sk.kz/ar2025/download/appendix-2-digitalization-en.pdf
5. https://samruk-energy.kz/images/kredit_komitet_en.pdf
6. https://documentolog.com/en/blog/documentolog-fenomen ; https://documentolog.com/en/clients ; https://documentolog.com/en/blog/kazatomprom-demeu-vybral-documentolog
7. https://kazpravda.kz/n/tokaev-potreboval-prekratit-praktiku-beskonechnyh-mezhvedomstvennyh-soglasovaniy/
8. https://cdb.kz/sistema/pravovaya-baza/ob-utverzhdenii-pravil-elektronnogo-dokumentooborota/
9. https://www.zakon.kz/obshestvo/6487993-perekhod-na-Aitu-v-mintsifry-sdelali-zayavlenie-o-WhatsApp-i-Telegram.html ; https://finance.kz/news/vse-gossluzhaschie-kazahstana-obyazany-pereyti-na-messendzher-aitu-do-15-sentyabrya
10. https://www.inform.kz/ru/iskusstvenniy-intellekt-v-kazahstane-ot-pilotov-k-realnim-rezultatam-83a223 ; https://astanahub.com/ru/article/mintsifry-testiruet-ii-agenta-po-polucheniiu-gosuslug ; https://tengrinews.kz/article/ministerstvo-ii-emu-bolsoe-nacalstvo-cto-izmenitsia-3212/
11. https://continent-online.com/document/?doc_id=1008034
12. https://informburo.kz/novosti/tokaev-sohranyaetsya-formalnyj-podhod-k-ispolneniyu-moih-poruchenij
13. https://www.zakon.kz/obshestvo/6529317-nizkuyu-ispolnitelskuyu-distsiplinu-otmetil-premer-bektenov-v-ryade-regionov.html
14. https://digitalbusiness.kz/2025-03-30/vhalyk-bank-rasskazali-ovnedreniiai-razvitii-tsifrovoy-ekosistemi-inovih-servisah/ ; https://digitalbusiness.kz/2026-01-05/ot-offerov-do-dokumentooborota-kak-halyk-vnedryaet-ii/
15. https://tengizchevroil.com/kazakhstani-content/2026/04/14/tco-s-kazakhstani-content-has-reached-71
16. https://www.trend.az/business/4184853.html ; https://daryo.uz/en/2026/06/10/uzbekistan-plans-30bn-investment-push-through-mining-sector-digitalization/
17. https://lex.uz/en/docs/6813902 ; https://daryo.uz/en/2026/10/23/uzbek-language-use-in-state-organizations-was-below-50-seven-years-ago-nodir-jonuzoq/
18. https://www.akchabar.kg/en/news/administratsiya-prezidenta-i-gosorgani-polnostyu-pereshli-na-elektronnij-dokumentooborot-ouaornzaeooxjscc ; https://tunduk.gov.kg/en/about
19. https://www.gse.kz/en/blog/personal-data-storage-kazakhstan ; https://www.bakermckenzie.com/en/insight/publications/2026/07/kazakhstan-new-amendments-to-personal-data-legislation
20. https://amcham.kz/wp-content/uploads/2026/05/2026-05-15_AmCham_DataLocalization_Issue-Brief_ENG_v5.pdf ; https://www.mondaq.com/new-technology/1817424/
21. https://www.ey.com/en_kz/technical/tax-alerts/2025/12/law-on-artificial-intelligence-kazakhstan ; https://astanatimes.com/2025/11/kazakhstan-adopts-central-asias-first-ai-law/
22. https://zakon.uchet.kz/rus/docs/P1600000832
23. https://www.zakon.kz/obshestvo/6534631-massovyy-sboy-v-rabote-servisov-yandeks-ministerstvo-ii-kazakhstana-sdelalo-zayavlenie.html ; https://www1.ru/news/2026/11/15/sboi-iandeksa-obernulsia-proverkoi-kazaxstan-vyiasnit-gde-xraniatsia-dannye-polzovatelei.html
24. https://www.zakon.kz/pravo/6448162-v-kazakhstane-utverdili-normy-vremeni-po-perevodu-dokumentov-s-russkogo-yazyka-na-gosudarstvennyy-i-obratno.html ; https://kazpravda.kz/n/ne-prosto-perevodit-a-dumat/
25. https://www.zakon.kz/pravo/6537550-utverzhdeny-trebovaniya-k-obespecheniyu-informatsionnoy-bezopasnosti-bankov.html
26. https://sk.kz/press-center/news/78539/?lang=en ; https://kapital.kz/economic/153317/samruk-khazyna-i-ego-dochki-budut-otdavat-prioritet-kazahstanskim-it-resheniyam-pri-zakupkah.html
27. https://baq.kz/bitpeytin-zhinalystar-quzhatty-kelisu-zhumysy-tiimsiz-zhumys-toqaev-ukimetti-synga-aldy-293793/
28. https://www.nur.kz/politics/kazakhstan/1950476-totalnaya-byurokratiya-tokaev-prizval-gosorgany-provodit-soveschaniya-onlayn/
29. https://www.inform.kz/ru/pustie-predlozheniya-i-bespoleznie-prezentatsii-dolzhni-uyti-v-proshloe-tokaev-obratilsya-k-gosapparatu-3482fd
30. https://www.inform.kz/ru/pravitelstvo-kazahstana-potrebovalo-sokratit-soglasovaniya-iotcheti-vgosorganah-8f34bddb
31. https://www.gov.kz/memleket/entities/abay/press/news/details/957516?lang=ru
32. https://24.kz/ru/news/social/789795-v-kazakhstane-rastet-spros-na-uslugi-perevodchikov
33. https://astanahub.com/ru/blog/problema-transkribatsii-smeshannoi-rechi-osobennost-kazakhstanskogo-konteksta-i-neobkhodimost-sistemno ; https://kapital.kz/info/yazykovaya-model
34. https://astanahub.com/en/blog/ii-v-kompanii-pochemu-piloty-ne-vzletaiut-i-kak-pereiti-ot-chat-bota-k-rabochemu-assistentu
35. https://documentolog.com/en/artificial-intelligence
36. https://kazpravda.kz/n/chem-kazllm-otlichaetsya-ot-chatgpt/
37. https://issai.nu.edu.kz/tilmash/ ; https://issai.nu.edu.kz/2025/09/05/issai-launches-tilsync-real-time-transcription-and-translation-for-multilingual-events/
38. https://astanahub.com/en/article/kazakhstanskaia-ii-platforma-aica-sozdaet-novyi-rynok-rechevoi-analitiki ; https://www.newsfilecorp.com/release/281304/AICA-Announces-Meeting-Coordination-AI-Assistant-Launch
39. https://helpdesk.bitrix24.com/open/19318370/ ; https://astanahub.com/en/blog/44-polzovatelei-bitriks24-v-kazakhstane-ispolzuiut-ai
40. https://club.directum.ru/award/357842
41. https://kontur.ru/press/news/81149-avtomaticheskiy_ii_protokol_onlayn_vstrech ; https://www1.ru/news/2026/05/31/pervyi-ii-dlia-cinovnikov-vnesli-v-reestr-rossiiskogo-po-on-piset-protokoly-i-oformliaet-poruceniia.html
