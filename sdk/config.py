import json
import os
from pathlib import Path


HAI_PRESET = dict(
    # auth_url="https://auth.app.haisecurity.cn",
    # api_base="https://api.cn1.app.haisecurity.cn/api",
    # refresh_token_cookie="hai_prod_refresh_token",
    # access_token_cookie="hai_prod_access_token",
    # tenant_cookie="hai_tid",
    auth_url="https://auth.app.lane-rde.gwm.com.cn",
    api_base="https://api.cn1.app.lane-rde.gwm.com.cn/api",
    refresh_token_cookie="lane_rde_refresh_token",
    access_token_cookie="lane_rde_access_token",
    tenant_cookie="lane_tid",
)

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
)

CONFIG_KEYS = dict(
    client_id="HAI_CLIENT_ID",
    client_secret="HAI_CLIENT_SECRET",
    tenant_id="HAI_TENANT_ID",
    auth_url="HAI_AUTH_URL",
    api_base="HAI_API_BASE",
    access_token="HAI_ACCESS_TOKEN",
    refresh_token="HAI_REFRESH_TOKEN",
    refresh_token_cookie="HAI_REFRESH_TOKEN_COOKIE",
    access_token_cookie="HAI_ACCESS_TOKEN_COOKIE",
    tenant_cookie="HAI_TENANT_COOKIE",
    redis_host="HAI_REDIS_HOST",
    redis_port="HAI_REDIS_PORT",
    redis_db="HAI_REDIS_DB",
    redis_password="HAI_REDIS_PASSWORD",
    redis_key_prefix="HAI_REDIS_KEY_PREFIX",
    api_timeout="HAI_API_TIMEOUT",
    debug="HAI_DEBUG",
)

JSON_KEYS = dict(
    client_id="hai_client_id",
    client_secret="hai_client_secret",
    tenant_id="hai_tenant_id",
    auth_url="hai_auth_url",
    api_base="hai_api_base",
    access_token="hai_access_token",
    refresh_token="hai_refresh_token",
    refresh_token_cookie="hai_refresh_token_cookie",
    access_token_cookie="hai_access_token_cookie",
    tenant_cookie="hai_tenant_cookie",
    redis_host="hai_redis_host",
    redis_port="hai_redis_port",
    redis_db="hai_redis_db",
    redis_password="hai_redis_password",
    redis_key_prefix="hai_redis_key_prefix",
    api_timeout="hai_api_timeout",
    debug="hai_debug",
)


class HaiConfig:
    """Load SDK configuration from kwargs, config file, and environment variables."""

    DEFAULT_CONFIG_FILE = "hai_config.json"
    DEFAULT_API_TIMEOUT = 300
    DEFAULT_REDIS_PORT = 6379
    DEFAULT_REDIS_DB = 0
    DEFAULT_REDIS_KEY_PREFIX = "hai_sdk:token"

    def __init__(self, config_file_name=None, conf=None, **kwargs):
        self._values = dict()
        self._explicit = set()
        self._apply_defaults()
        self._load_from_env()
        self._load_from_file(config_file_name or self.DEFAULT_CONFIG_FILE)
        self._apply_conf(conf)
        self._apply_kwargs(kwargs)
        self._finalize_defaults()

    def _set(self, key, value, explicit=False):
        self._values[key] = value
        if explicit:
            self._explicit.add(key)

    def _apply_defaults(self):
        self._set("auth_url", HAI_PRESET["auth_url"])
        self._set("api_base", HAI_PRESET["api_base"])
        self._set("refresh_token_cookie", HAI_PRESET["refresh_token_cookie"])
        self._set("access_token_cookie", HAI_PRESET["access_token_cookie"])
        self._set("tenant_cookie", HAI_PRESET["tenant_cookie"])

    def _load_from_env(self):
        for field, env_name in CONFIG_KEYS.items():
            value = os.environ.get(env_name)
            if value is not None:
                self._set(field, value, explicit=True)

    def _load_from_file(self, config_file_name):
        for path in (Path.cwd() / config_file_name, Path.home() / config_file_name):
            if not path.is_file():
                continue
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
            for field, json_key in JSON_KEYS.items():
                if json_key in data:
                    self._set(field, data[json_key], explicit=True)
            break

    def _apply_conf(self, conf):
        if not conf:
            return
        for field, json_key in JSON_KEYS.items():
            if json_key in conf:
                self._set(field, conf[json_key], explicit=True)
            elif field in conf:
                self._set(field, conf[field], explicit=True)

    def _apply_kwargs(self, kwargs):
        key_map = dict(
            config_file_name=None,
            conf=None,
            client_id="client_id",
            client_secret="client_secret",
            tenant_id="tenant_id",
            auth_url="auth_url",
            api_base="api_base",
            access_token="access_token",
            refresh_token="refresh_token",
            refresh_token_cookie="refresh_token_cookie",
            access_token_cookie="access_token_cookie",
            tenant_cookie="tenant_cookie",
            redis_host="redis_host",
            redis_port="redis_port",
            redis_db="redis_db",
            redis_password="redis_password",
            redis_key_prefix="redis_key_prefix",
            api_timeout="api_timeout",
            debug="debug",
        )
        for arg, field in key_map.items():
            if arg in kwargs and kwargs[arg] is not None and field:
                self._set(field, kwargs[arg], explicit=True)

    def _finalize_defaults(self):
        if "auth_url" not in self._explicit:
            self._set("auth_url", HAI_PRESET["auth_url"])
        if "api_base" not in self._explicit:
            self._set("api_base", HAI_PRESET["api_base"])

    def get(self, key, default=None):
        return self._values.get(key, default)

    def set(self, key, value):
        self._set(key, value, explicit=True)

    @property
    def client_id(self):
        return self.get("client_id")

    @property
    def client_secret(self):
        return self.get("client_secret")

    @property
    def tenant_id(self):
        return self.get("tenant_id")

    @property
    def auth_url(self):
        return self.get("auth_url")

    @property
    def api_base(self):
        return self.get("api_base")

    @property
    def access_token(self):
        return self.get("access_token")

    @access_token.setter
    def access_token(self, value):
        self._set("access_token", value)

    @property
    def refresh_token(self):
        return self.get("refresh_token")

    @refresh_token.setter
    def refresh_token(self, value):
        self._set("refresh_token", value)

    @property
    def refresh_token_cookie(self):
        return self.get("refresh_token_cookie")

    @property
    def access_token_cookie(self):
        return self.get("access_token_cookie")

    @property
    def tenant_cookie(self):
        return self.get("tenant_cookie")

    @property
    def redis_host(self):
        return self.get("redis_host")

    @property
    def redis_port(self):
        value = self.get("redis_port", self.DEFAULT_REDIS_PORT)
        return int(value)

    @property
    def redis_db(self):
        value = self.get("redis_db", self.DEFAULT_REDIS_DB)
        return int(value)

    @property
    def redis_password(self):
        return self.get("redis_password")

    @property
    def redis_key_prefix(self):
        return self.get("redis_key_prefix", self.DEFAULT_REDIS_KEY_PREFIX)

    @property
    def api_timeout(self):
        value = self.get("api_timeout", self.DEFAULT_API_TIMEOUT)
        return int(value)

    @property
    def debug(self):
        value = self.get("debug", False)
        if isinstance(value, str):
            return value.lower() in ("1", "true", "yes")
        return bool(value)

    def service_url(self, service):
        return f"{self.api_base.rstrip('/')}/{service.strip('/')}/"
