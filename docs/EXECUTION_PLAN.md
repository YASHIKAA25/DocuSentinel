# Execution Plan

## Phase 0 — Preflight and audit

- [x] Inspect repository structure, README, backend modules, Compose, dependencies, and existing tests.
- [x] Inspect applicable `AGENTS.md`; no root file existed, and frontend instructions apply only to frontend changes. Created concise root instructions.
- [x] Check runtime and avoid reading `.env`.
- [x] Establish test baseline: 19 passed.
- [x] Record repository limitation: no `.git` metadata, so status/diffs are unavailable.

## Phase 1 — Audit and architecture plan

- [x] Create `AUDIT_REPORT.md` and `ARCHITECTURE_GAP_ANALYSIS.md` from traced code and executed tests.
- [x] Record P0 access isolation and demo-auth risks; no DB or external services available.

## Phase 2 — Safe implementation

- [x] Enforce workspace and organization filters for document detail/search, controls, evidence, comparisons, and reports.
- [x] Make demo principal fallback depend on development environment only, not missing LLM credentials.
- [x] Add regression tests for isolation and fallback behavior.
- [x] Run full backend unit tests: 27 passed.
- [x] Require role and written justification for legacy finding reviews; record review and audit rows.
- [x] Restrict synthetic data seeding to development and secure auth cookies outside development.

## Phase 3 — Runtime and handover

- [x] Frontend typecheck and lint passed via direct local binary invocation.
- [x] Verify Docker Compose startup, PostgreSQL/Redis readiness, live bootstrap login/logout, and frontend HTTP response.
- [x] Record actual limitations for live Groq and the complete Acme demo workflow.
- [x] Add Linux setup, API, architecture, evaluation, security, user, and limitation documentation.
- [ ] Run browser end-to-end and complete Acme demo workflow.

## Deferred due to session/environment scope

No migration, data rewrite, deployment, external publication, or real-data demo was performed. Larger product work such as FTS migration, model-quality evaluation, object storage, malware scanning, OAuth/SSO, operational telemetry, and production hardening remains.
