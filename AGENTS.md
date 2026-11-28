# Repository development instructions

- Backend: Python 3.11+, FastAPI, SQLAlchemy, PostgreSQL/pgvector, Redis, and Celery. Backend modules live under `backend/`.
- Run backend unit tests from the repository root with ` $env:PYTHONPATH='backend'; python -m unittest discover -v -s backend/tests -p 'test_*.py'` in PowerShell, or `PYTHONPATH=backend python -m unittest discover -v -s backend/tests -p 'test_*.py'` on Linux.
- Docker Compose defines the local PostgreSQL, Redis, API, worker, and frontend stack (`docker compose up --build`).
- Keep API routers under `backend/api/v1/`, domain logic under `backend/services/`, ORM models under `backend/models/`, and configuration under `backend/core/`.
- Never print `.env` or credentials. Do not reset or delete databases, storage, migrations, or user data.
- There is no Git metadata in this checkout; inspect files before editing and do not assume a clean diff.
