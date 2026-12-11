DEFAULT_PAGE_SIZE = 1000


class ExposureService:
    SERVICE = "exposure"

    def __init__(self, client):
        self._client = client

    def exposes(self, offset=0, limit=DEFAULT_PAGE_SIZE, params=None):
        params = dict(params or {})
        params.update(offset=offset, limit=limit)
        return self._client.request(self.SERVICE, "exposes/sync/", params=params)

    def scopes(self, offset=0, limit=DEFAULT_PAGE_SIZE, params=None):
        params = dict(params or {})
        params.update(offset=offset, limit=limit)
        return self._client.request(self.SERVICE, "scopes/sync/", params=params)

    def endpoints(self, offset=0, limit=DEFAULT_PAGE_SIZE, params=None):
        params = dict(params or {})
        params.update(offset=offset, limit=limit)
        return self._client.request(self.SERVICE, "endpoints/sync/", params=params)
