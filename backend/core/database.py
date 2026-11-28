from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from core.config import get_settings


settings = get_settings()
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def initialize_database() -> None:
    """Create the local schema and apply additive changes safely on startup."""
    from sqlalchemy import text

    import models.document  # noqa: F401 - registers all models

    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    # Create new tables first, then upgrade prototype tables additively.
    Base.metadata.create_all(bind=engine)
    with engine.begin() as connection:
        # Existing prototype databases are upgraded additively; no user data is deleted.
        additive_columns = {
            "users": {
                "tenant_id": "VARCHAR(100) NOT NULL DEFAULT 'demo-tenant'",
                "role": "VARCHAR(50) NOT NULL DEFAULT 'CONTRIBUTOR'",
                "full_name": "VARCHAR(255)",
                "is_superuser": "BOOLEAN NOT NULL DEFAULT FALSE",
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
            },
            "audit_events": {
                "tenant_id": "VARCHAR(100) NOT NULL DEFAULT 'legacy'",
                "actor": "VARCHAR(255) NOT NULL DEFAULT 'legacy'",
                "organization_id": "UUID",
                "workspace_id": "UUID",
                "actor_id": "VARCHAR(255) NOT NULL DEFAULT 'legacy'",
                "actor_email": "VARCHAR(255) NOT NULL DEFAULT 'legacy'",
                "actor_role": "VARCHAR(50) NOT NULL DEFAULT 'legacy'",
                "ip_address": "VARCHAR(50)",
            },
            "organizations": {
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
            },
            "workspaces": {
                "updated_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
            },
            "documents": {
                "organization_id": "UUID",
                "workspace_id": "UUID",
                "metadata_json": "JSONB DEFAULT '{}'::jsonb",
                "updated_at": "TIMESTAMP",
            },
            "document_versions": {
                "file_size": "INTEGER",
                "mime_type": "VARCHAR(100)",
                "sha256_checksum": "VARCHAR(64)",
            },
            "document_chunks": {
                "document_id": "UUID",
                "organization_id": "UUID",
                "workspace_id": "UUID",
                "chunk_index": "INTEGER DEFAULT 0",
                "structural_location": "VARCHAR(255)",
                "block_type": "VARCHAR(50) DEFAULT 'paragraph'",
                "metadata_json": "JSONB DEFAULT '{}'::jsonb",
                "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
            },
            "compliance_findings": {
                "created_at": "TIMESTAMP",
                "policy_name": "VARCHAR(255)",
                "document_id": "UUID",
                "page_number": "INTEGER",
                "section_heading": "VARCHAR(500)",
                "recommended_action": "TEXT",
                "metadata_json": "JSONB DEFAULT '{}'::jsonb",
                "updated_at": "TIMESTAMP",
            }
        }
        for table, columns in additive_columns.items():
            for name, definition in columns.items():
                connection.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {name} {definition}"))

