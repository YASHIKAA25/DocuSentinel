import json
import logging
from datetime import datetime, timedelta
from typing import Any, Optional

try:
    import redis
except ImportError:
    redis = None  # type: ignore[assignment]

from core.config import get_settings

logger = logging.getLogger(__name__)

SESSION_TTL_SECONDS = 12 * 60 * 60  # 12-hour sliding inactivity timeout


class RedisClient:
    _instance: Optional[Any] = None

    @classmethod
    def get_client(cls) -> Any:
        if cls._instance is None:
            if redis is None:
                raise RuntimeError("Redis package is not installed")
            settings = get_settings()
            cls._instance = redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=3.0,
                socket_timeout=3.0,
            )
        return cls._instance

    @classmethod
    def is_healthy(cls) -> bool:
        try:
            return bool(cls.get_client().ping())
        except Exception as exc:
            logger.warning("Redis health check failed (%s)", type(exc).__name__)
            return False


class SessionRegistry:
    """Server-side session registry with user indexing and 12-hour sliding inactivity timeout."""

    @staticmethod
    def _client() -> Any:
        return RedisClient.get_client()

    @classmethod
    def create_session(
        cls,
        session_id: str,
        user_id: str,
        email: str,
        organization_id: str,
        workspace_id: str,
        role: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> dict[str, Any]:
        client = cls._client()
        now = datetime.utcnow().isoformat()
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "email": email,
            "organization_id": organization_id,
            "workspace_id": workspace_id,
            "role": role,
            "ip_address": ip_address or "",
            "user_agent": user_agent or "",
            "created_at": now,
            "last_activity_at": now,
        }
        session_key = f"session:{session_id}"
        user_sessions_key = f"user_sessions:{user_id}"

        pipe = client.pipeline()
        pipe.setex(session_key, SESSION_TTL_SECONDS, json.dumps(session_data))
        pipe.sadd(user_sessions_key, session_id)
        pipe.expire(user_sessions_key, SESSION_TTL_SECONDS * 2)
        pipe.execute()

        return session_data

    @classmethod
    def get_session(cls, session_id: str) -> Optional[dict[str, Any]]:
        client = cls._client()
        raw = client.get(f"session:{session_id}")
        if not raw:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None

    @classmethod
    def touch_session(cls, session_id: str) -> bool:
        """Sliding refresh: updates last_activity_at and resets the 12-hour expiration window."""
        client = cls._client()
        session_key = f"session:{session_id}"
        raw = client.get(session_key)
        if not raw:
            return False
        try:
            data = json.loads(raw)
            data["last_activity_at"] = datetime.utcnow().isoformat()
            client.setex(session_key, SESSION_TTL_SECONDS, json.dumps(data))
            return True
        except Exception as exc:
            logger.warning("Could not touch session %s: %s", session_id, exc)
            return False

    @classmethod
    def update_workspace(cls, session_id: str, workspace_id: str, role: str) -> Optional[dict[str, Any]]:
        client = cls._client()
        session_key = f"session:{session_id}"
        raw = client.get(session_key)
        if not raw:
            return None
        try:
            data = json.loads(raw)
            data["workspace_id"] = workspace_id
            data["role"] = role
            data["last_activity_at"] = datetime.utcnow().isoformat()
            client.setex(session_key, SESSION_TTL_SECONDS, json.dumps(data))
            return data
        except Exception as exc:
            logger.warning("Could not update session workspace %s: %s", session_id, exc)
            return None

    @classmethod
    def revoke_session(cls, session_id: str) -> None:
        client = cls._client()
        session_key = f"session:{session_id}"
        raw = client.get(session_key)
        user_id = None
        if raw:
            try:
                user_id = json.loads(raw).get("user_id")
            except Exception:
                pass

        pipe = client.pipeline()
        pipe.delete(session_key)
        if user_id:
            pipe.srem(f"user_sessions:{user_id}", session_id)
        pipe.execute()

    @classmethod
    def revoke_all_user_sessions(cls, user_id: str) -> int:
        """Immediately revokes all active sessions for a user across all devices."""
        client = cls._client()
        user_sessions_key = f"user_sessions:{user_id}"
        session_ids = client.smembers(user_sessions_key)
        if not session_ids:
            return 0

        pipe = client.pipeline()
        for sid in session_ids:
            pipe.delete(f"session:{sid}")
        pipe.delete(user_sessions_key)
        pipe.execute()
        return len(session_ids)

    @classmethod
    def is_healthy(cls) -> bool:
        return RedisClient.is_healthy()
