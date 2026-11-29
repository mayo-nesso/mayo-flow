"""A small in-memory record store with JSON dump and load.

Records are dicts with an "id". Every write takes the store lock and adds
one entry to the audit log.
"""
import copy
import json
import threading

from . import clock


class Store:
    def __init__(self):
        self._lock = threading.RLock()
        self._data = {}
        self._seq = {}
        self._audit = []
        self.caches = {}

    def transaction(self):
        """The store lock, for code that must read and write as one step."""
        return self._lock

    def next_id(self, prefix):
        with self._lock:
            self._seq[prefix] = self._seq.get(prefix, 0) + 1
            return f"{prefix}_{self._seq[prefix]}"

    def put(self, collection, record):
        with self._lock:
            rows = self._data.setdefault(collection, {})
            action = "update" if record["id"] in rows else "create"
            rows[record["id"]] = copy.deepcopy(record)
            self._log(action, collection, record["id"])
            return copy.deepcopy(record)

    def get(self, collection, record_id):
        with self._lock:
            row = self._data.get(collection, {}).get(record_id)
            return copy.deepcopy(row)

    def all(self, collection):
        with self._lock:
            rows = self._data.get(collection, {}).values()
            return [copy.deepcopy(row) for row in rows]

    def delete(self, collection, record_id):
        with self._lock:
            rows = self._data.get(collection, {})
            if rows.pop(record_id, None) is not None:
                self._log("delete", collection, record_id)

    def audit_entries(self, collection=None):
        with self._lock:
            return [dict(e) for e in self._audit
                    if collection is None or e["collection"] == collection]

    def _log(self, action, collection, record_id):
        self._audit.append({
            "at": clock.now_iso(),
            "action": action,
            "collection": collection,
            "id": record_id,
        })

    def dump(self):
        with self._lock:
            return json.dumps({"data": self._data, "seq": self._seq},
                              sort_keys=True)

    @classmethod
    def load(cls, text):
        raw = json.loads(text)
        store = cls()
        store._data = raw["data"]
        store._seq = raw["seq"]
        return store
