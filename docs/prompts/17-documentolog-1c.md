# 17 · Documentolog and 1C connectors (X4 X5)

**Goal:** approved протоколы and letters land in the customer's document system; поручения live in 1C where that is the system of record.

**Documentolog:** Open API key per org; send a signed protocol/letter as a document, receive the registration number, track its route; the ЕСЭДО path goes through Documentolog/DOC24, never direct.
**1C:** via OData (`/odata/standard.odata`) and a small HTTP-service extension (.cfe) shipped in `integrations/1c/` for 1C:Документооборот: create a Поручение with the responsible person and deadline, read status, attach the protocol file. Verify object names against ИТС docs or a live base first.

**Accept:** recorded-fixture tests; a design-partner checklist in the PR (what was verified live vs assumed).
