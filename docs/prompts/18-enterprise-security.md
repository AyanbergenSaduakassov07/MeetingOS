# 18 · Enterprise security: SSO/SCIM, sovereign tenants, residency, observability, billing (X16 P5 P9 P10 P13 M12)

**Do:**
1. OIDC/SAML SSO (Entra, Keycloak, Google) and SCIM provisioning.
2. A residency tag on org/object; egress and export blocked when the target region differs; tenant profiles KZ/EU/UAE.
3. Backup/restore CLI, HA notes, OpenTelemetry traces/metrics, health dashboards.
4. Metering: org seats, processed hours, live-interpretation event hours; licence file for on-prem.
5. Compliance pack docs in `docs/security/`: KZ (PD law Art. 12, AI Law 230-VIII, Res. 832, ARDFM 35/188), GDPR DPIA template, EU AI Act transparency, SOC 2 control mapping.

**Accept:** an SSO login e2e against a Keycloak container; residency tests; a restore drill documented.
