class PaginatedResults:
    """Lazy paginated results, similar to Wiz SDK query pagination."""

    DEFAULT_PAGE_SIZE = 100

    def __init__(self, request_fn, page_size=None, attrs=None):
        self._request_fn = request_fn
        self._page_size = page_size or self.DEFAULT_PAGE_SIZE
        self._attrs = attrs
        self._offset = 0
        self._loaded = False
        self._exhausted = False
        self._page = []
        self._items = []

    @property
    def page(self):
        if not self._loaded:
            self._load_next_page()
        return list(self._page)

    @property
    def items(self):
        return list(self._items)

    def __iter__(self):
        index = 0
        while True:
            while index < len(self._items):
                yield self._items[index]
                index += 1
            if self._exhausted:
                return
            self._load_next_page()

    def query_next_page(self, stream=False):
        if self._exhausted:
            return False
        self._load_next_page()
        has_more = bool(self._next)
        if stream and self._loaded:
            self._items = []
        return has_more

    def all(self):
        return list(self)

    def _load_next_page(self):
        resp = self._request_fn(limit=self._page_size, offset=self._offset)
        results = resp.get("results", [])
        if self._attrs:
            page = [{attr: item.get(attr) for attr in self._attrs} for item in results]
        else:
            page = results
        self._page = page
        self._items.extend(page)
        self._next = resp.get("next")
        self._loaded = True
        self._offset += self._page_size
        if not self._next:
            self._exhausted = True
