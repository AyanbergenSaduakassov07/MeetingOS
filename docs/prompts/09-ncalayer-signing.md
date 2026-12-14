# 09 · ЭЦП signing through NCALayer (X3)

**Goal:** the chair signs approved minutes or a letter with a Kazakh ЭЦП; the signed record is legally valid.

**Do:**
1. Browser: connect to NCALayer `wss://127.0.0.1:13579`, sign the frozen artifact hash/text as CAdES (`createCAdESFromBase64`). Show clear errors when NCALayer is not running.
2. Server: store the CMS signature and verify it (signer IIN/BIN, certificate validity, OCSP/CRL where reachable). Only `approved` artifacts can be signed; state becomes `signed`.
3. Export: PDF with a signature info page plus a `.cms` file.
4. Feature flag per org (KZ only).

**Accept:** unit tests with a test certificate from the НУЦ RK test PKI (document how to obtain one; never commit private keys); manual verification steps in the PR; en/ru/kk.
