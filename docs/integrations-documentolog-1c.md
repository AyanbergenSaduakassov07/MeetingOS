# Documentolog and 1C connectors: findings (prompt 17, not built)

Status 2026-12-15: **not built on purpose.** Prompt 17 says to verify object names against live docs first. What public sources show does not match the prompt, and there is no test environment, so fixtures would be invented.

## Documentolog (verified from documentolog.com/en/integrations-business/api)
- Product is **Documentolog Business**, a signing exchange, not the ЕСЭДО/DOC24 registry. Needs the Business plan and an API key from Integrations > "API Documentolog".
- Auth: `POST https://apibusiness.documentolog.com/json/external/oauth/token` with header `api-key`; the body creates the document (`aAttachments` = **URLs** of files, `mRecipient` IIN/BIN/phone/email, `sSender` IIN/BIN, `sSetWebhookUrl`, `iRecipientSignatureRequired`, signature method lists). Returns a 30-day Bearer token scoped to that document.
- Statuses arrive by **webhook** (`document_sent`, `signer_signed`, `signer_declined`, `document_completed`, each with `doc_id`). No registration number or route tracking is documented.
- Limits that conflict with our flow: the sender must also sign (no draft, no sender-less send); signing order is not configurable; **no test environment** (tests run in production).

### Gaps against prompt 17
1. "Receive the registration number, track its route": not in the public API. Needs the DOC24/ЕСЭДО API, which is not public; ask Documentolog for the spec.
2. Files go in by URL: Saidkeep would need a short-lived signed download link for the approved minutes (the `.cms` and text), plus a public webhook endpoint.
3. Our own ЭЦП (prompt 09) and Documentolog's sender signature are two signatures; decide which one is the legal one.

## 1C (not verified)
OData `/odata/standard.odata` and the 1C:Документооборот Поручение object names need ИТС docs or a live base. Nothing to verify against offline.

## Design-partner checklist (to close before building)
- [ ] Which system does the pilot customer use: Documentolog Business, DOC24/ЕСЭДО, or 1C:Документооборот?
- [ ] Documentolog: API key and a test IIN/BIN; the DOC24 spec if registration numbers are needed.
- [ ] 1C: a test base or ИТС access; OData published for the Документооборот configuration; who may install the .cfe.
- [ ] Which signature counts: Saidkeep's NCALayer CMS or the sender signature inside Documentolog.
- [ ] A public HTTPS URL for webhooks and signed file links (pilot deploy).

## Suggested first build once answered
`backend/connectors/documentolog.py` implementing the existing `Connector` protocol is a poor fit (it is task-shaped). Add a separate `DocumentSink` protocol (`send_document(approval, file) -> external_id`, `status(external_id)`), a webhook route that verifies a shared secret, and recorded-fixture tests from real responses captured by the design partner.
