"""A read cache for who holds a ticket and what state it is in."""


class OwnerCache:
    def __init__(self, store):
        self._store = store
        self._rows = {}
        self.hits = 0
        self.misses = 0

    def snapshot(self, ticket_id):
        """{"owner_id", "status"} for a ticket, or None if it is unknown."""
        row = self._rows.get(ticket_id)
        if row is not None:
            self.hits += 1
            return dict(row)
        self.misses += 1
        ticket = self._store.get("tickets", ticket_id)
        if ticket is None:
            return None
        row = {"owner_id": ticket["owner_id"], "status": ticket["status"]}
        self._rows[ticket_id] = row
        return dict(row)

    def owner_of(self, ticket_id):
        row = self.snapshot(ticket_id)
        return None if row is None else row["owner_id"]

    def invalidate(self, ticket_id):
        self._rows.pop(ticket_id, None)

    def clear(self):
        self._rows.clear()


def owner_cache(store):
    """The cache that belongs to a store. One per store."""
    if "owner" not in store.caches:
        store.caches["owner"] = OwnerCache(store)
    return store.caches["owner"]
