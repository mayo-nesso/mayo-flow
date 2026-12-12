"""Events that sell tickets."""
from . import clock
from .errors import BadRequest, NotFound
from .money import require_cents

COUNTED = ("valid", "used")


def create_event(store, name, venue, starts_at, capacity, price_cents):
    if not name or not venue:
        raise BadRequest("name and venue are required")
    if type(capacity) is not int or capacity < 1:
        raise BadRequest("capacity must be a positive whole number")
    require_cents(price_cents, "price")
    clock.parse(starts_at)
    event_id = store.next_id("evt")
    event = {
        "id": event_id,
        "number": int(event_id.split("_")[1]),
        "name": name,
        "venue": venue,
        "starts_at": starts_at,
        "capacity": capacity,
        "price_cents": price_cents,
        "created_at": clock.now_iso(),
    }
    return store.put("events", event)


def get_event(store, event_id):
    event = store.get("events", event_id)
    if event is None:
        raise NotFound("event not found")
    return event


def list_events(store):
    return sorted(store.all("events"), key=lambda e: e["starts_at"])


def sold_count(store, event_id):
    return sum(1 for t in store.all("tickets")
               if t["event_id"] == event_id and t["status"] in COUNTED)


def remaining(store, event):
    return event["capacity"] - sold_count(store, event["id"])


def has_started(event):
    return clock.has_passed(event["starts_at"])
