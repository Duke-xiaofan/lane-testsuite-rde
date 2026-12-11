import logging
import time

import httpx

from sdk.config import DEFAULT_USER_AGENT
from sdk.exceptions import HaiAuthError
from sdk.token_store import create_token_store

logger = logging.getLogger(__name__)


def _jwt_exp(token):
    try:
        import base64
        import json

        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload))
        return data.get("exp")
    except Exception:
        return None


class TokenManager:
    """Manage Hai login, refresh token, and access token lifecycle."""

    REFRESH_MARGIN_SECONDS = 60

    def __init__(self, config):
        self.config = config
        self.store = create_token_store(config)

    def ensure_access_token(self):
        if self._access_token_valid():
            return self.store.get_access_token()
        if self.store.get_refresh_token():
            try:
                self.refresh_access_token()
                return self.store.get_access_token()
            except HaiAuthError:
                if not self._can_login():
                    raise
        if self._can_login():
            return self._login_and_refresh()
        raise HaiAuthError(
            "No valid access token. Provide hai_client_id/hai_client_secret, "
            "or hai_refresh_token."
        )

    def _can_login(self):
        return bool(self.config.client_id and self.config.client_secret)

    def _login_and_refresh(self):
        self.login()
        self.refresh_access_token()
        return self.store.get_access_token()

    def _access_token_valid(self):
        token = self.store.get_access_token()
        if not token:
            return False
        exp = _jwt_exp(token)
        if exp is None:
            return True
        return exp - time.time() > self.REFRESH_MARGIN_SECONDS

    def login(self):
        url = f"{self.config.auth_url.rstrip('/')}/api/login"
        response = httpx.Client(http2=True).post(
            url,
            json=dict(
                client_id=self.config.client_id,
                client_secret=self.config.client_secret,
            ),
            headers=dict(
                **{"content-type": "application/json", "user-agent": DEFAULT_USER_AGENT},
            ),
            timeout=self.config.api_timeout,
        )
        if response.status_code != 200:
            raise HaiAuthError(f"login failed, status_code={response.status_code}, body={response.text}")
        refresh_token = response.cookies.get(self.config.refresh_token_cookie)
        if not refresh_token:
            raise HaiAuthError(f"login succeeded but missing cookie: {self.config.refresh_token_cookie}")
        self.store.set_refresh_token(refresh_token)
        if self.config.debug:
            logger.debug("login succeeded, refresh token stored")

    def refresh_access_token(self):
        if not self.store.get_refresh_token():
            if self._can_login():
                return self._login_and_refresh()
            raise HaiAuthError("refresh token is required to refresh access token")
        url = f"{self.config.auth_url.rstrip('/')}/api/token/refresh"
        response = httpx.Client(http2=True).get(
            url,
            cookies=dict(**{self.config.refresh_token_cookie: self.store.get_refresh_token()}),
            headers=dict(**{"user-agent": DEFAULT_USER_AGENT}),
            timeout=self.config.api_timeout,
        )
        if response.status_code != 200:
            if self._can_login():
                if self.config.debug:
                    logger.debug("refresh failed, retry login")
                return self._login_and_refresh()
            raise HaiAuthError(
                f"refresh_access_token failed, status_code={response.status_code}, body={response.text}"
            )
        access_token = response.cookies.get(self.config.access_token_cookie)
        if not access_token:
            raise HaiAuthError(f"refresh succeeded but missing cookie: {self.config.access_token_cookie}")
        self.store.set_access_token(access_token)
        if self.config.debug:
            logger.debug("access token refreshed")

    def invalidate_access_token(self):
        self.store.clear_access_token()
