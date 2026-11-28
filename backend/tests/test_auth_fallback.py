import unittest
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
from starlette.requests import Request

from core.config import Settings
from core.security import get_principal


def request():
    return Request({"type": "http", "method": "GET", "path": "/", "headers": []})


class AuthenticationFallbackTests(unittest.TestCase):
    @patch("core.redis.SessionRegistry.get_session", return_value=None)
    @patch("core.security.get_settings")
    def test_production_never_uses_demo_principal_when_provider_key_missing(self, settings_mock, _):
        settings_mock.return_value = Settings(environment="production", local_mock=True)
        with self.assertRaises(HTTPException) as error:
            get_principal(request(), authorization=None, docusentinel_session=None, db=MagicMock())
        self.assertEqual(error.exception.status_code, 401)

    @patch("core.redis.SessionRegistry.get_session", return_value=None)
    @patch("core.security.get_settings")
    def test_development_keeps_local_demo_principal(self, settings_mock, _):
        settings_mock.return_value = Settings(environment="development", local_mock=False)
        principal = get_principal(
            request(), authorization=None, docusentinel_session=None, db=MagicMock()
        )
        self.assertEqual(principal.role, "OWNER")
        self.assertEqual(principal.organization_id, "demo-org")

    @patch("core.redis.SessionRegistry.get_session", return_value=None)
    @patch("core.security.get_settings")
    def test_development_rejects_expired_supplied_session(self, settings_mock, _):
        settings_mock.return_value = Settings(environment="development", local_mock=True)
        with self.assertRaises(HTTPException) as error:
            get_principal(
                request(), authorization="Bearer expired-session", docusentinel_session=None,
                db=MagicMock()
            )
        self.assertEqual(error.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
