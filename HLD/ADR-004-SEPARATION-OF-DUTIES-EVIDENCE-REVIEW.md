# ADR-004: Separation of Duties & Mandatory Justification in Evidence Review

## Status
Accepted

## Context
SOC 2 and ISO 27001 compliance frameworks mandate separation of duties. If a contributor can upload evidence and approve their own submission, audit validity is compromised. Furthermore, unreasoned one-click approvals fail external audit scrutiny.

## Decision
1. **Self-Approval Prevention**: The backend explicitly verifies `submitter_id != reviewer_id` on all evidence approval actions.
2. **Mandatory Written Justification**: Any evidence Approval, Rejection, or Escalation requires a non-empty `justification_comment` (minimum 5 characters) explaining the decision basis.
3. **Audit Trail Linkage**: Every review decision triggers an immutable `AuditEvent` capturing actor, role, decision, justification, control ID, and document version.

## Consequences
- Guarantees dual-custody audit defensibility.
- Contributor cannot bypass review controls.
