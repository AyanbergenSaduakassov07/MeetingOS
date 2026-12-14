# 11 · Negotiation room, entity graph, counterparty dossier, brief, follow-up (A4 M4 M5 I3 G1)

**Goal:** a negotiation with a foreign partner in KK/RU/EN, interpreted live, ending with agreed points both sides confirm.

**Do:**
1. Entities: `entities`, `entity_aliases` (KK/RU/EN transliterations), `record_entities`; extraction links records to counterparties; a merge UI for duplicates.
2. Counterparty dossier page: timeline of meetings, promises both ways, concessions, open issues, contradictions placeholder.
3. Negotiation mode in LiveHost: two language lanes, live interpretation (existing translation + TTS from 06), a concessions ledger panel ("we gave / they gave"), and red lines entered before the meeting.
4. Close-out: bilingual "agreed points" page; a guest link lets the counterparty confirm or comment; confirmation stored with timestamps.
5. Pre-negotiation brief (I3) from the dossier plus open records.
6. Follow-up agent (G1): drafts the follow-up letter in the counterparty's language, AI-labelled, sent on approval.

**Accept:** tests for entity alias resolution (e.g. «Самрук-Энерго» = Samruk-Energy); Playwright on a demo negotiation; guest confirmation needs no account and is token-scoped.
