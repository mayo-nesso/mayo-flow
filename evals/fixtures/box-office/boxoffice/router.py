"""The route table and the dispatcher."""
from collections import namedtuple

from . import authz, idempotency
from .errors import AppError

Route = namedtuple("Route", "handler public")

ROUTES = {}
READ_METHODS = ("GET",)


def route(method, path, public=False):
    """Register a handler `handler(ctx, params) -> (status, body)`."""
    def register(handler):
        ROUTES[(method, path)] = Route(handler, public)
        return handler
    return register


def dispatch(method, path, ctx, params):
    entry = ROUTES.get((method, path))
    if entry is None:
        return 404, {"error": "no such route"}
    try:
        if not entry.public:
            ctx["customer"] = authz.authenticate(ctx)
        if method in READ_METHODS:
            return entry.handler(ctx, params)
        return idempotency.run_once(
            ctx, f"{method} {path}", params,
            lambda: entry.handler(ctx, params))
    except AppError as error:
        return error.status, {"error": error.message}
