# ADR-003: Redis-Backed Server-Side Session Registry with 12-Hour Inactivity Timeout

## Status
Accepted

## Context
Stateless JWTs cannot be immediately revoked upon logout, password change, or member deactivation without waiting for token expiry or maintaining a global blocklist. Enterprise compliance requires immediate multi-device revocation.

## Decision
Implement server-side session registry in Redis.
- Maintain session keys: `session:{session_id}` storing user ID, organization ID, workspace ID, role, and last activity timestamp.
- Maintain user index: `user_sessions:{user_id}` (Redis Set) containing all active session IDs for the user.
- Enforce 12-hour sliding inactivity timeout: authenticated requests update `last_activity_at` and refresh session TTL.
- Immediate revocation: delete all keys in `user_sessions:{user_id}` on logout, password reset, or member deactivation.
- Authentication fails closed if Redis is unreachable.

## Consequences
- Immediate revocation across all devices.
- No reliance on invalid wildcard `DEL session:*` commands.
- Secure session lifecycle adhering to SOC 2 Type II session management requirements.
