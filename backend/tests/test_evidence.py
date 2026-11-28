import unittest
from unittest.mock import MagicMock
from uuid import uuid4
from fastapi import HTTPException

from core.security import Principal
from models.evidence import EvidenceMapping
from services.evidence_service import EvidenceService


class EvidenceWorkflowTests(unittest.TestCase):
    def test_separation_of_duties_prevents_submitter_self_approval(self):
        user_id = uuid4()
        mapping_id = uuid4()

        # Submitter is user_id
        mock_mapping = EvidenceMapping(
            id=mapping_id,
            organization_id=uuid4(),
            workspace_id=uuid4(),
            control_id=uuid4(),
            document_id=uuid4(),
            version_id=uuid4(),
            chunk_id=uuid4(),
            status="Pending Review",
            submitted_by_id=user_id,
        )

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_mapping

        # Reviewer is also the same user_id (self-approval attempt)
        submitter_as_reviewer = Principal(
            user_id=str(user_id),
            email="submitter@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="REVIEWER",
        )

        with self.assertRaises(HTTPException) as ctx:
            EvidenceService.review_evidence_mapping(
                db=mock_db,
                mapping_id=mapping_id,
                decision="Approved",
                justification_comment="Looks good to me because I submitted it.",
                principal=submitter_as_reviewer,
            )
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Separation of duties violation", ctx.exception.detail)

    def test_mandatory_justification_enforcement(self):
        submitter_id = uuid4()
        reviewer_id = uuid4()
        mapping_id = uuid4()

        mock_mapping = EvidenceMapping(
            id=mapping_id,
            organization_id=uuid4(),
            workspace_id=uuid4(),
            control_id=uuid4(),
            document_id=uuid4(),
            version_id=uuid4(),
            chunk_id=uuid4(),
            status="Pending Review",
            submitted_by_id=submitter_id,
        )

        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_mapping

        reviewer = Principal(
            user_id=str(reviewer_id),
            email="reviewer@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="REVIEWER",
        )

        # Empty justification attempt
        with self.assertRaises(HTTPException) as ctx:
            EvidenceService.review_evidence_mapping(
                db=mock_db,
                mapping_id=mapping_id,
                decision="Approved",
                justification_comment="",
                principal=reviewer,
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("mandatory", ctx.exception.detail.lower())


if __name__ == "__main__":
    unittest.main()
