# ЭЦП signing (NCALayer)

The chair signs approved minutes with a Kazakh ЭЦП key. The browser asks NCALayer for a detached CAdES signature over the approved text (UTF-8); the server verifies it and stores it.

## Turn it on
Per organisation: set `ecp_signing` to `true` in `Organization.settings`. Orgs without the flag keep the plain "sign" state change. With the flag, `POST /api/approvals/{id}/sign` requires `cms_base64`.

## What the server checks
- the CMS digest equals SHA-256 of the approved text, and the text still matches its approval hash;
- the RSA signature over the signed attributes verifies with the signer certificate in the CMS;
- the certificate is valid now; IIN/BIN are read from the subject.

Not checked yet (marked `shortcut:` in `backend/meetings/signing.py`): chain to the НУЦ РК root, OCSP/CRL, GOST keys. Required before this is legal evidence.

## Get a test certificate (never commit private keys)
1. Install NCALayer from pki.gov.kz.
2. Request a test key set from the НУЦ РК test centre (pki.gov.kz, test environment), saved as a `.p12` file kept outside the repo.
3. Unit tests do not need it: they sign with a self-signed certificate generated in the test.

## Manual verification
1. Start NCALayer, open a meeting's approved minutes, press "Sign with ЭЦП", pick the `.p12`, enter its password.
2. Expect state `signed`; `GET /api/approvals/{id}/signature` shows your IIN and certificate serial.
3. Download `signature.cms` and check it independently: `openssl cms -verify -inform DER -in minutes.cms -content text.txt -noverify` (text.txt is the approved text, UTF-8).
4. Negative checks: stop NCALayer (clear "not running" message); cancel in NCALayer; edit the draft after approval (sign refused).

## Open
- NCALayer message format is from public docs, unverified on a live install.
- PDF with a signature info page is not built; the `.cms` file and signer metadata endpoint are.
