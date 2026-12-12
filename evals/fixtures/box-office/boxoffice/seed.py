"""Demo data and imports of records from before the code format change."""
from . import clock, customers, events, orders, payments, tickets


def legacy_ticket(store, event, owner_id, seq):
    """Add a ticket that carries a code in the old BO<event>/<seq> format."""
    ticket = {
        "id": store.next_id("tkt"),
        "event_id": event["id"],
        "seq": seq,
        "code": f"BO{event['number']}/{seq:04d}",
        "owner_id": owner_id,
        "price_cents": event["price_cents"],
        "status": "valid",
        "issued_at": clock.now_iso(),
    }
    saved = store.put("tickets", ticket)
    order = {
        "id": store.next_id("ord"),
        "customer_id": owner_id,
        "event_id": event["id"],
        "ticket_ids": [saved["id"]],
        "subtotal_cents": event["price_cents"],
        "fee_cents": 0,
        "total_cents": event["price_cents"],
        "status": "paid",
        "created_at": clock.now_iso(),
    }
    store.put("orders", order)
    store.put("ticket_orders", {"id": saved["id"], "order_id": order["id"]})
    payments.charge(store, owner_id, order["total_cents"], order["id"])
    return saved


def demo(store):
    """A small box office: one event, one old-format ticket."""
    staff = customers.create_customer(store, "Sam", "sam@example.org",
                                      role="staff")
    ann = customers.create_customer(store, "Ann", "ann@example.org")
    event = events.create_event(store, "Spring Gig", "Town Hall",
                                "2027-04-01T20:00:00Z", 100, 2500)
    legacy_ticket(store, event, ann["id"], 1)
    orders.create_order(store, ann["id"], event["id"], 2)
    return {"staff": staff, "ann": ann, "event": event,
            "tickets": tickets.list_for_owner(store, ann["id"])}
