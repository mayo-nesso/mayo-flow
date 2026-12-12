"""Tickets: issue, find, check in and refund."""
from . import cache, clock, codes, events
from .errors import Conflict, NotFound
from .money import require_cents


def issue_ticket(store, event, owner_id, price_cents):
    require_cents(price_cents, "price")
    with store.transaction():
        seq = _next_seq(store, event["id"])
        ticket = {
            "id": store.next_id("tkt"),
            "event_id": event["id"],
            "seq": seq,
            "code": codes.make_code(event["number"], seq),
            "owner_id": owner_id,
            "price_cents": price_cents,
            "status": "valid",
            "issued_at": clock.now_iso(),
        }
        saved = store.put("tickets", ticket)
        cache.owner_cache(store).invalidate(saved["id"])
        return saved


def _next_seq(store, event_id):
    seqs = [t["seq"] for t in store.all("tickets")
            if t["event_id"] == event_id]
    return max(seqs, default=0) + 1


def get_ticket(store, ticket_id):
    ticket = store.get("tickets", ticket_id)
    if ticket is None:
        raise NotFound("ticket not found")
    return ticket


def list_for_owner(store, owner_id):
    rows = [t for t in store.all("tickets") if t["owner_id"] == owner_id]
    return sorted(rows, key=lambda t: t["issued_at"])


def list_for_event(store, event_id):
    rows = [t for t in store.all("tickets") if t["event_id"] == event_id]
    return sorted(rows, key=lambda t: t["seq"])


def find_by_code(store, code):
    parsed = codes.parse_code(code)
    event_id = f"evt_{parsed['event_no']}"
    for ticket in store.all("tickets"):
        if ticket["event_id"] == event_id and ticket["seq"] == parsed["seq"]:
            return ticket
    raise NotFound("ticket not found")


def check_in(store, ticket_id):
    with store.transaction():
        ticket = get_ticket(store, ticket_id)
        if ticket["status"] != "valid":
            raise Conflict("ticket is not valid")
        ticket["status"] = "used"
        saved = store.put("tickets", ticket)
        cache.owner_cache(store).invalidate(ticket_id)
        return saved


def refund_ticket(store, ticket_id):
    with store.transaction():
        ticket = get_ticket(store, ticket_id)
        if ticket["status"] != "valid":
            raise Conflict("ticket is not valid")
        event = events.get_event(store, ticket["event_id"])
        if events.has_started(event):
            raise Conflict("event has started")
        ticket["status"] = "refunded"
        ticket["owner_id"] = None
        ticket["refunded_at"] = clock.now_iso()
        saved = store.put("tickets", ticket)
        cache.owner_cache(store).invalidate(ticket_id)
        return saved
