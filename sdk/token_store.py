import logging

logger = logging.getLogger(__name__)


def _jwt_ttl(token, default):
    try:
        import base64
        import json
        import time

        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload))
        exp = data.get("exp")
        if exp:
            return max(int(exp - time.time()), 1)
    except Exception:
        pass
    return default


class MemoryTokenStore:
    """Keep tokens in process memory, similar to Wiz SDK."""

    DEFAULT_ACCESS_TTL = 900
    DEFAULT_REFRESH_TTL = 86400

    def __init__(self, config):
        self.config = config
        self._access_token = config.get("access_token")
        self._refresh_token = config.get("refresh_token")

    def get_access_token(self):
        return self._access_token

    def get_refresh_token(self):
        return self._refresh_token

    def set_access_token(self, access_token):
        self._access_token = access_token
        self.config.access_token = access_token

    def set_refresh_token(self, refresh_token):
        self._refresh_token = refresh_token
        self.config.refresh_token = refresh_token

    def clear_access_token(self):
        self._access_token = None
        self.config.access_token = None


class RedisTokenStore:
    """Persist tokens in Redis when redis is configured."""

    DEFAULT_ACCESS_TTL = 900
    DEFAULT_REFRESH_TTL = 86400

    def __init__(self, config):
        try:
            import redis
        except ImportError as exc:
            raise ImportError(
                "redis package is required when hai_redis_host is configured. "
                "Install it with: pip install redis"
            ) from exc

        self.config = config
        self._redis = redis.Redis(
            host=config.redis_host,
            port=config.redis_port,
            db=config.redis_db,
            password=config.redis_password or None,
            decode_responses=True,
        )
        self._access_key = self._token_key("access_token")
        self._refresh_key = self._token_key("refresh_token")
        self._load_initial_tokens()

    def _token_key(self, name):
        parts = [
            self.config.redis_key_prefix.rstrip(":"),
            self.config.tenant_id or "default",
            name,
        ]
        return ":".join(parts)

    def _load_initial_tokens(self):
        access_token = self._redis.get(self._access_key)
        refresh_token = self._redis.get(self._refresh_key)
        if not access_token:
            access_token = self.config.get("access_token")
        if not refresh_token:
            refresh_token = self.config.get("refresh_token")
        if access_token:
            self.config.access_token = access_token
        if refresh_token:
            self.config.refresh_token = refresh_token

    def get_access_token(self):
        token = self._redis.get(self._access_key)
        if token:
            self.config.access_token = token
        return token or self.config.get("access_token")

    def get_refresh_token(self):
        token = self._redis.get(self._refresh_key)
        if token:
            self.config.refresh_token = token
        return token or self.config.get("refresh_token")

    def set_access_token(self, access_token):
        ttl = _jwt_ttl(access_token, self.DEFAULT_ACCESS_TTL)
        self._redis.set(self._access_key, access_token, ex=ttl)
        self.config.access_token = access_token
        if self.config.debug:
            logger.debug("access token saved to redis key=%s ttl=%s", self._access_key, ttl)

    def set_refresh_token(self, refresh_token):
        ttl = _jwt_ttl(refresh_token, self.DEFAULT_REFRESH_TTL)
        self._redis.set(self._refresh_key, refresh_token, ex=ttl)
        self.config.refresh_token = refresh_token
        if self.config.debug:
            logger.debug("refresh token saved to redis key=%s ttl=%s", self._refresh_key, ttl)

    def clear_access_token(self):
        self._redis.delete(self._access_key)
        self.config.access_token = None


def create_token_store(config):
    if config.redis_host:
        return RedisTokenStore(config)
    return MemoryTokenStore(config)
