# Security Notes

## Implemented controls

- Server-side Redis sessions and HttpOnly cookies; `Secure` is now enabled outside development.
- Role checks for protected operations, and a development-only implicit OWNER fallback. Missing Groq credentials no longer enable that fallback in non-development environments.
- Reusable workspace/organization query filters are applied to document detail/list/search, controls, evidence mappings, comparisons, and reports.
- Evidence submission verifies the control, document, version, and chunk are in the caller's workspace. Review enforces separation of duties and a written justification.
- Upload extension, declared MIME, size, empty-file, and PDF-signature checks; generated storage names and checksum.
- Prompt evidence is marked untrusted; answer citation IDs are restricted to retrieved chunk IDs.

## Material gaps

This is not a security certification or production security review. Passwords use a custom salted SHA-256 construction, not Argon2id/bcrypt/scrypt. Registration is open. Local filesystem storage has no malware scan, encryption-at-rest configuration, retention control, or authorized download adapter. Some organization/member/audit routes and legacy findings flows need additional isolation review. Tenant scoping has unit-level SQL construction tests but no live multi-tenant database integration tests. CSRF/rate limits/security headers, SSO, secret rotation, backup/recovery tests, and comprehensive audit immutability are not verified.

Set a strong `SECRET_KEY`, unique bootstrap credentials, and TLS in any non-local deployment. Never place provider secrets in frontend variables or commit `.env`. Do not use this repository as production-ready SaaS without closing the gaps above.
