# Known Limitations and Readiness

## Product readiness

- **Local demonstration:** plausible with Docker Compose and synthetic data, but not runtime-verified in this session.
- **Controlled customer pilot:** not ready until tenant isolation has database-backed adversarial tests, registration/session/security flows are hardened, and storage/operations are agreed.
- **Production SaaS:** not ready. No independent security review or production deployment evidence exists.
- **Compliance status:** DocuSentinel organizes evidence and preparation tasks; it does not certify or guarantee compliance.

## Engineering limitations

- There is no Alembic migration environment despite Alembic being a dependency; startup creates tables and applies additive DDL.
- Older local database volumes may predate current model columns. Startup now adds the observed missing user/org/workspace/document/audit columns additively and maps legacy required user/audit fields. Further differences may surface as the application starts; inspect backend logs rather than deleting the database volume.
- Current embeddings are deterministic hashed tokens. Retrieval fetches a complete scoped chunk set and ranks in Python; PostgreSQL FTS and pgvector indexes are not used for search.
- No labeled AI evaluation or live Groq verification was run. OCR does not render sparse PDF pages. Contradiction/staleness analysis is limited and not a verified general capability.
- Local filesystem storage lacks malware scanning, retention enforcement, and a production object-store adapter. Worker failure recovery/dead-letter operations are incomplete; enqueue fallback runs processing in the API request.
- Password hashing is custom salted SHA-256 rather than a dedicated password KDF. Registration is open. Rate limits, CSRF protections, SSO, security headers, tracing, monitoring, and backup recovery validation are not verified.
- Some organization/member/audit and legacy findings endpoints require more consistent workspace authorization and review-path hardening.
- The browser demo, Docker stack, database integration, Linux runtime, and Acme sample scenario were not executed in the available environment.
