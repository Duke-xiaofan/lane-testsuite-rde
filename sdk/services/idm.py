DEFAULT_PAGE_SIZE = 1000


class IdmService:
    SERVICE = "idm"

    def __init__(self, client):
        self._client = client

    def get_user(self, user_id):
        return self._client.request(self.SERVICE, f"users/{user_id}/")

    def get_users(self, offset=0, **params):
        params.update(offset=offset, limit=DEFAULT_PAGE_SIZE, deleted=False)
        resp = self._client.request(self.SERVICE, "users/", params=params)
        return resp.get("results", [])
