DEFAULT_PAGE_SIZE = 1000


class ConnectorService:
    """Connector service: cloud connectors and their subscriptions."""

    SERVICE = "connector"

    def __init__(self, client):
        self._client = client

    # ------------------------------------------------------------------
    # connectors
    # ------------------------------------------------------------------
    def get_connectors(self, params=None):
        """Return connectors, forwarding optional query filters to the API."""
        return self._client.request(self.SERVICE, "connectors/", params=params)

    def iter_connectors(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over connectors."""
        return self._client.paginate(
            self.SERVICE, "connectors/", params=params, page_size=page_size
        )

    def get_connector(self, connector_id):
        return self._client.request(self.SERVICE, f"connectors/{connector_id}/")

    def create_connector(self, data):
        return self._client.request(self.SERVICE, "connectors/", method="post", data=data)

    def update_connector(self, connector_id, data):
        return self._client.request(
            self.SERVICE, f"connectors/{connector_id}/", method="patch", data=data
        )

    def delete_connector(self, connector_id):
        return self._client.request(
            self.SERVICE, f"connectors/{connector_id}/", method="delete"
        )

    def validate_connector_name(self, data):
        """Check whether a connector name is available before creating it."""
        return self._client.request(
            self.SERVICE, "connectors/valid_name/", method="post", data=data
        )

    def get_scan_progress(self):
        """Return the progress of the running connector scan (takes no query params)."""
        return self._client.request(self.SERVICE, "connectors/scan_progress/")

    def rescan_connector(self, connector_id, data=None):
        """Trigger a rescan for a single connector, optionally with rescan options."""
        return self._client.request(
            self.SERVICE, f"connectors/{connector_id}/rescan/", method="post", data=data or {}
        )

    # ------------------------------------------------------------------
    # subscriptions
    # ------------------------------------------------------------------
    def get_subscriptions(self, params=None):
        return self._client.request(self.SERVICE, "subscriptions/", params=params)

    def iter_subscriptions(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over connector subscriptions."""
        return self._client.paginate(
            self.SERVICE, "subscriptions/", params=params, page_size=page_size
        )

    def rescan_subscriptions(self, data=None):
        """Trigger a rescan for subscriptions, optionally with rescan options."""
        return self._client.request(
            self.SERVICE, "subscriptions/rescan/", method="post", data=data or {}
        )
