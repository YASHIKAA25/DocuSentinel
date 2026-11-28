import unittest
from unittest.mock import MagicMock, patch

from core.redis import RedisClient


class RedisHealthTests(unittest.TestCase):
    @patch("core.redis.RedisClient.get_client")
    def test_healthy_redis_ping_returns_true(self, get_client):
        client = MagicMock()
        client.ping.return_value = True
        get_client.return_value = client

        self.assertTrue(RedisClient.is_healthy())
        client.ping.assert_called_once_with()

    @patch("core.redis.RedisClient.get_client")
    def test_redis_connection_error_returns_false(self, get_client):
        client = MagicMock()
        client.ping.side_effect = ConnectionError("unavailable")
        get_client.return_value = client

        self.assertFalse(RedisClient.is_healthy())


if __name__ == "__main__":
    unittest.main()
