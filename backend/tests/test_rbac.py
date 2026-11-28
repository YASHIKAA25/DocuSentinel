import unittest
from core.security import Principal, ROLE_PERMISSIONS, ROLES


class RBACTests(unittest.TestCase):
    def test_all_canonical_roles_exist(self):
        expected = ["OWNER", "ADMIN", "COMPLIANCE_MANAGER", "CONTRIBUTOR", "REVIEWER", "VIEWER"]
        self.assertEqual(sorted(ROLES), sorted(expected))

    def test_separation_of_duties_contributor_cannot_review_evidence(self):
        contributor = Principal(
            user_id="u1",
            email="contributor@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="CONTRIBUTOR",
        )
        self.assertTrue(contributor.has_permission("evidence:submit"))
        self.assertFalse(contributor.has_permission("evidence:review"))

    def test_reviewer_can_review_but_cannot_delete_org_or_create_controls(self):
        reviewer = Principal(
            user_id="u2",
            email="reviewer@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="REVIEWER",
        )
        self.assertTrue(reviewer.has_permission("evidence:review"))
        self.assertFalse(reviewer.has_permission("control:create"))
        self.assertFalse(reviewer.has_permission("org:delete"))

    def test_viewer_is_strictly_read_only(self):
        viewer = Principal(
            user_id="u3",
            email="viewer@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="VIEWER",
        )
        for perm in ROLE_PERMISSIONS["VIEWER"]:
            self.assertTrue(perm.endswith(":view"), f"Viewer has non-read-only permission: {perm}")
        self.assertFalse(viewer.has_permission("document:upload"))
        self.assertFalse(viewer.has_permission("document:delete"))
        self.assertFalse(viewer.has_permission("evidence:submit"))
        self.assertFalse(viewer.has_permission("evidence:review"))

    def test_owner_exclusive_permissions(self):
        owner = Principal(
            user_id="u0",
            email="owner@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="OWNER",
        )
        admin = Principal(
            user_id="u4",
            email="admin@example.com",
            organization_id="org1",
            workspace_id="ws1",
            role="ADMIN",
        )
        self.assertTrue(owner.has_permission("org:transfer"))
        self.assertTrue(owner.has_permission("org:manage_billing"))
        self.assertFalse(admin.has_permission("org:transfer"))
        self.assertFalse(admin.has_permission("org:manage_billing"))


if __name__ == "__main__":
    unittest.main()
