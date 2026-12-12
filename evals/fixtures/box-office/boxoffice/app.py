"""The app: a store plus a way to call routes."""
from . import router
from . import routes  # noqa: F401  (registers the routes)
from .store import Store


class App:
    def __init__(self, store=None):
        self.store = store or Store()

    def call(self, method, path, actor=None, key=None, params=None):
        ctx = {"store": self.store, "actor": actor, "idempotency_key": key}
        return router.dispatch(method, path, ctx, params or {})


def create_app(store=None):
    return App(store)
