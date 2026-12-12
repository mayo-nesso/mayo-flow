"""Event routes."""
from .. import authz, events
from ..router import route


def _view(store, event):
    view = {k: event[k] for k in ("id", "name", "venue", "starts_at",
                                  "capacity", "price_cents")}
    view["remaining"] = events.remaining(store, event)
    return view


@route("GET", "/events")
def list_all(ctx, params):
    store = ctx["store"]
    return 200, {"events": [_view(store, e) for e in events.list_events(store)]}


@route("GET", "/events/show")
def show(ctx, params):
    store = ctx["store"]
    return 200, _view(store, events.get_event(store, params.get("event_id")))


@route("POST", "/events")
def create(ctx, params):
    authz.require_staff(ctx)
    event = events.create_event(
        ctx["store"], params.get("name"), params.get("venue"),
        params.get("starts_at"), params.get("capacity"),
        params.get("price_cents"))
    return 201, _view(ctx["store"], event)
