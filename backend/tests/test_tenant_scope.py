import unittest
from types import SimpleNamespace
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from core.tenant import tenant_scope
from models.control import Control
from models.document import Document
from models.evidence import EvidenceMapping


class TenantScopeTests(unittest.TestCase):
    def setUp(self):
        self.org_id = uuid4()
        self.workspace_id = uuid4()
        self.principal = SimpleNamespace(
            organization_id=str(self.org_id),
            workspace_id=str(self.workspace_id),
            tenant_id=str(self.org_id),
        )

    def test_document_scope_requires_workspace_or_legacy_org_row(self):
        statement = select(Document).where(tenant_scope(Document, self.principal))
        sql = str(statement.compile(dialect=postgresql.dialect()))
        self.assertIn("documents.workspace_id", sql)
        self.assertIn("documents.organization_id", sql)
        self.assertIn("documents.tenant_id", sql)

    def test_models_without_tenant_id_are_workspace_scoped(self):
        for model in (Control, EvidenceMapping):
            with self.subTest(model=model.__name__):
                sql = str(select(model).where(tenant_scope(model, self.principal)).compile(
                    dialect=postgresql.dialect()
                ))
                self.assertIn("workspace_id", sql)
                self.assertIn("organization_id", sql)

    def test_invalid_principal_scope_fails_closed(self):
        invalid = SimpleNamespace(
            organization_id="not-a-uuid", workspace_id="not-a-uuid", tenant_id="not-a-uuid"
        )
        sql = str(select(Control).where(tenant_scope(Control, invalid)).compile(
            dialect=postgresql.dialect()
        ))
        self.assertIn("false", sql.lower())


if __name__ == "__main__":
    unittest.main()
