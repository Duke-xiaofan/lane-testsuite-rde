class InventoryService:
    SERVICE = "inventory"

    def __init__(self, client):
        self._client = client

    def list_assets(self, asset_type, params=None):
        """通用资产查询：``GET /inventory/{asset_type}s/``。

        :param asset_type: 资产类型，取 ``inventory.yaml`` 中的 ``code``，如 ``access_key``。
        :param params: 查询参数，如 ``external_id``、``limit``、``offset``。
        """
        return self._client.request(self.SERVICE, f"{asset_type}s/", params=params)

    def paginate_assets(self, asset_type, params=None, attrs=None, page_size=None):
        """通用资产分页查询，参数含义同 :meth:`list_assets`。"""
        return self._client.paginate(
            self.SERVICE, f"{asset_type}s/", params=params, attrs=attrs, page_size=page_size
        )

    def get_db_servers(self, params=None):
        return self._client.paginate(self.SERVICE, "database_servers/", params=params)

    def get_db_server(self, global_id):
        return self._client.request(self.SERVICE, f"database_servers/{global_id}/native_json/")

    def get_bucket(self, global_id):
        return self._client.request(self.SERVICE, f"buckets/{global_id}/native_json/")

    def get_proxy_rule(self, global_id):
        return self._client.request(self.SERVICE, f"proxy_rules/{global_id}/native_json/")

    def get_firewalls(self, params=None):
        return self._client.paginate(self.SERVICE, "firewalls/", params=params)

    def get_firewall(self, global_id):
        return self._client.request(self.SERVICE, f"firewalls/{global_id}/native_json/")

    def get_subscription(self, subscription_external_id):
        resp = self._client.request(
            self.SERVICE,
            "subscriptions/",
            params=dict(external_id=subscription_external_id),
        )
        results = resp.get("results", [])
        if not results:
            return {}
        return results[0]

    def get_subscriptions(self):
        resp = self._client.request(self.SERVICE, "subscriptions/", params=dict(limit=1000))
        return resp.get("results", [])

