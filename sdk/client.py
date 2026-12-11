import logging
from urllib.parse import urljoin

import httpx

from sdk.auth import TokenManager
from sdk.config import DEFAULT_USER_AGENT, HaiConfig
from sdk.exceptions import HaiAPIError
from sdk.pagination import PaginatedResults
from sdk.services.inventory import InventoryService
from sdk.services.control import ControlService
from sdk.services.exposure import ExposureService
from sdk.services.graph import GraphService
from sdk.services.idm import IdmService
from sdk.services.connector import ConnectorService
from sdk.services.dspm import DspmService

logger = logging.getLogger(__name__)


class HaiAPIClient:
    """Hai API client with configuration, token management, and pagination."""

    def __init__(self, conf=None, **kwargs):
        self.config = HaiConfig(conf=conf, **kwargs)
        self.auth = TokenManager(self.config)
        self.inventory = InventoryService(self)
        self.control = ControlService(self)
        self.exposure = ExposureService(self)
        self.graph = GraphService(self)
        self.idm = IdmService(self)
        self.connector = ConnectorService(self)
        self.dspm = DspmService(self)

    def _build_headers(self):
        access_token = self.auth.ensure_access_token()
        cookie_parts = []
        if self.config.tenant_id:
            cookie_parts.append(f"{self.config.tenant_cookie}={self.config.tenant_id}")
        cookie_parts.append(f"{self.config.access_token_cookie}={access_token}")
        headers = dict(
            **{"Cookie": ";".join(cookie_parts), "User-Agent": DEFAULT_USER_AGENT},
        )
        if self.config.tenant_id:
            headers["X-TenantId"] = self.config.tenant_id
        return headers

    def request(self, service, action, method="get", params=None, data=None, retry_auth=True):
        params = params or {}
        data = data or {}
        base_url = self.config.service_url(service)
        url = urljoin(base_url, action)
        headers = self._build_headers()
        if self.config.debug:
            logger.debug("request %s %s params=%s data=%s", method.upper(), url, params, data)
        try:
            with httpx.Client(http2=True) as client:
                resp = client.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    json=data if method.lower() != "get" else None,
                    timeout=self.config.api_timeout,
                )
        except httpx.HTTPError as exc:
            raise HaiAPIError(str(exc)) from exc

        if resp.status_code == 401 and retry_auth:
            self.auth.invalidate_access_token()
            self.auth.refresh_access_token()
            return self.request(service, action, method=method, params=params, data=data, retry_auth=False)

        if resp.status_code > 299:
            raise HaiAPIError(
                f"request failed: {service}{action}",
                status_code=resp.status_code,
                response_text=resp.text,
            )
        if resp.status_code == 204 or not resp.text:
            return {}
        return resp.json()

    def exist(self, service, action, method="get", params=None, data=None):
        params = params or {}
        data = data or {}
        base_url = self.config.service_url(service)
        url = urljoin(base_url, action)
        headers = self._build_headers()
        with httpx.Client(http2=True) as client:
            resp = client.request(
                method,
                url,
                headers=headers,
                params=params,
                json=data if method.lower() != "get" else None,
                timeout=self.config.api_timeout,
            )
        return resp.status_code <= 299

    def download(self, service, action, params=None, retry_auth=True):
        """Fetch a binary resource (e.g. a report file) and return its raw bytes."""
        params = params or {}
        base_url = self.config.service_url(service)
        url = urljoin(base_url, action)
        headers = self._build_headers()
        if self.config.debug:
            logger.debug("download GET %s params=%s", url, params)
        try:
            with httpx.Client(http2=True) as client:
                resp = client.request(
                    "get",
                    url,
                    headers=headers,
                    params=params,
                    timeout=self.config.api_timeout,
                )
        except httpx.HTTPError as exc:
            raise HaiAPIError(str(exc)) from exc

        if resp.status_code == 401 and retry_auth:
            self.auth.invalidate_access_token()
            self.auth.refresh_access_token()
            return self.download(service, action, params=params, retry_auth=False)

        if resp.status_code > 299:
            raise HaiAPIError(
                f"download failed: {service}{action}",
                status_code=resp.status_code,
                response_text=resp.text,
            )
        return resp.content

    def paginate(self, service, action, params=None, attrs=None, page_size=None):
        params = params or {}

        def request_fn(limit, offset):
            return self.request(
                service,
                action,
                params=dict(limit=limit, offset=offset, **params),
            )

        return PaginatedResults(request_fn, page_size=page_size, attrs=attrs)

    def paginate_all(self, service, action, params=None, attrs=None, page_size=None):
        return self.paginate(service, action, params=params, attrs=attrs, page_size=page_size).all()
