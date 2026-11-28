import json
import unittest
from unittest.mock import MagicMock, patch
from core.redis import SessionRegistry, SESSION_TTL_SECONDS


class SessionRegistryTests(unittest.TestCase):
    @patch("core.redis.RedisClient.get_client")
    def test_session_lifecycle_with_redis(self, mock_get_client):
        mock_redis = MagicMock()
        mock_pipeline = MagicMock()
        mock_redis.pipeline.return_value = mock_pipeline
        mock_get_client.return_value = mock_redis

        # 1. Create Session
        session_id = "test-session-123"
        session = SessionRegistry.create_session(
            session_id=session_id,
            user_id="user-456",
            email="auditor@example.com",
            organization_id="org-789",
            workspace_id="ws-101",
            role="REVIEWER",
        )
        self.assertEqual(session["session_id"], session_id)
        self.assertEqual(session["role"], "REVIEWER")
        mock_pipeline.setex.assert_called_once()
        mock_pipeline.sadd.assert_called_once_with("user_sessions:user-456", session_id)

        # 2. Get Session
        mock_redis.get.return_value = json.dumps(session)
        retrieved = SessionRegistry.get_session(session_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["email"], "auditor@example.com")

        # 3. Sliding Refresh (Touch)
        mock_redis.get.return_value = json.dumps(session)
        touched = SessionRegistry.touch_session(session_id)
        self.assertTrue(touched)
        mock_redis.setex.assert_called_once()

        # 4. Multi-Device Revocation
        mock_redis.smembers.return_value = {session_id, "test-session-456"}
        revoked_count = SessionRegistry.revoke_all_user_sessions("user-456")
        self.assertEqual(revoked_count, 2)


if __name__ == "__main__":
    unittest.main()
