# Customer Workflow Guide (Current Prototype)

This describes the implemented local product slice. It does not claim SOC 2, ISO 27001, GDPR, or other certification.

## Onboarding

1. A user can self-register through `/api/v1/auth/register`; the endpoint creates an organization and primary workspace. Member invitation and organization administration routes exist but need additional security and user-flow validation before customer use.
2. A workspace member uploads PDF, DOCX, TXT, CSV, XLSX, or image files through the web app or `/api/v1/documents`.
3. The API shows document/job status. Processing uses Celery when Redis is available, with a synchronous fallback when queue dispatch fails.
4. Frameworks/controls are represented in the current seeded synthetic dataset; control import routes also exist. Collections are not implemented as a separate product concept.

## Daily workflow

1. Browse uploaded documents and status.
2. Search with `/api/v1/search` or the workspace search UI.
3. Ask `/api/v1/rag/ask`; inspect cited document, version, excerpt, and page/structural location.
4. Use version comparison for supported text changes. Generalized contradiction and stale-evidence detection are not implemented.
5. Generate evidence candidates and submit a mapping to a control for review.
6. An authorized reviewer approves/rejects with a written reason; the submitter cannot approve their own mapping.
7. Inspect coverage/gaps and export Markdown/JSON reports. Reports are preparation aids only; human reviewers own compliance decisions.

## Demo guidance

The repository contains test fixtures, but the requested Acme SaaS end-to-end workflow was not run because the session lacked Docker/PostgreSQL/Redis. To demo locally, start Compose, register an owner, upload synthetic documents containing deliberately different policy statements, wait until Ready, run at least five search/analyst questions, inspect citations, submit and review a mapping, and export `/api/v1/reports/export.md`. Do not describe unexecuted results as measured product behavior.

## Roles

The code defines OWNER, ADMIN, COMPLIANCE_MANAGER, CONTRIBUTOR, REVIEWER, and VIEWER permissions. Confirm actual route enforcement in the live API before using role separation in a customer pilot; not every legacy endpoint is covered by the same policy boundary.
