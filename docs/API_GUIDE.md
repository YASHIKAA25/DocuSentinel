# API Guide

Run locally with Compose (see `LINUX_SETUP.md`) and open `/docs` for the live OpenAPI schema. Versioned application endpoints use `/api/v1`; `/`, `/health`, and `/ready` are root probes.

## Main endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Create a user, organization, workspace, and session |
| POST | `/api/v1/auth/login` | Create a Redis session and HttpOnly cookie |
| POST | `/api/v1/documents` | Upload document (multipart `file`, optional title/type/document_id) |
| GET | `/api/v1/documents` | List scoped documents with page/page_size filters |
| POST | `/api/v1/search` | Hybrid prototype search |
| POST | `/api/v1/rag/ask` | Grounded analyst question |
| POST | `/api/v1/evidence/suggest` | Generate candidate suggestions |
| POST | `/api/v1/evidence/mappings` | Submit candidate mapping for review |
| PATCH | `/api/v1/evidence/reviews/{mapping_id}` | Review mapping with justification |
| GET | `/api/v1/reports/coverage` | Scoped coverage summary |
| GET | `/api/v1/reports/gaps` | Scoped evidence-gap summary |
| GET | `/api/v1/reports/export.md` | Markdown report export |

Send `Authorization: Bearer <access_token>` or use the HttpOnly `docusentinel_session` cookie. Search and RAG request bodies include `query` and optional `top_k` (1–30). Upload returns document/version/job IDs and current processing status. Responses may include `X-Request-ID` and `X-Process-Time-Ms` headers.

Errors are ordinary FastAPI validation/HTTP errors; unhandled exceptions use `{request_id,error,detail}`. Some legacy routes have different response shapes. This guide describes current routes, not a stability guarantee for a production API.
