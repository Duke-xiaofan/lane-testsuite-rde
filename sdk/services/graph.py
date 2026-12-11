class GraphService:
    SERVICE = "graph"

    def __init__(self, client):
        self._client = client
        self.query_txt = {}

    def query(self, query_txt):
        self.query_txt = query_txt
        try:
            return self._client.request(self.SERVICE, "query/", method="post", data=query_txt)
        except Exception:
           return {"paths": [], "query_error": True}

    def search_count(self, query_txt):
        return self._client.request(self.SERVICE, "search_count/", method="post", data=query_txt)
