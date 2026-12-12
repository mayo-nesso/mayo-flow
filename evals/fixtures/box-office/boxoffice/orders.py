"""Orders: sell tickets to a customer and cancel the sale."""
from . import clock, customers, events, money, payments, tickets
from .errors import BadRequest, Conflict, Forbidden, NotFound

MAX_PER_ORDER = 8


def create_order(store, customer_id, event_id, quantity):
    if type(quantity) is not int or not 1 <= quantity <= MAX_PER_ORDER:
        raise BadRequest(f"quantity must be 1 to {MAX_PER_ORDER}")
    with store.transaction():
        customers.require_active_customer(store, customer_id)
        event = events.get_event(store, event_id)
        if events.has_started(event):
            raise Conflict("event has started")
        if events.remaining(store, event) < quantity:
            raise Conflict("not enough tickets left")
        subtotal = event["price_cents"] * quantity
        fee = money.fee_cents(subtotal)
        order = {
            "id": store.next_id("ord"),
            "customer_id": customer_id,
            "event_id": event_id,
            "ticket_ids": [],
            "subtotal_cents": subtotal,
            "fee_cents": fee,
            "total_cents": subtotal + fee,
            "status": "paid",
            "created_at": clock.now_iso(),
        }
        for _ in range(quantity):
            ticket = tickets.issue_ticket(store, event, customer_id,
                                          event["price_cents"])
            order["ticket_ids"].append(ticket["id"])
            store.put("ticket_orders", {"id": ticket["id"],
                                        "order_id": order["id"]})
        payments.charge(store, customer_id, order["total_cents"], order["id"])
        return store.put("orders", order)


def get_order(store, order_id):
    order = store.get("orders", order_id)
    if order is None:
        raise NotFound("order not found")
    return order


def list_for_customer(store, customer_id):
    rows = [o for o in store.all("orders") if o["customer_id"] == customer_id]
    return sorted(rows, key=lambda o: o["created_at"])


def order_of_ticket(store, ticket_id):
    link = store.get("ticket_orders", ticket_id)
    return None if link is None else get_order(store, link["order_id"])


def refund_ticket(store, ticket_id):
    """Refund one ticket at its face price. The fee stays with the box office."""
    with store.transaction():
        ticket = tickets.refund_ticket(store, ticket_id)
        order = order_of_ticket(store, ticket_id)
        if order is None:
            raise Forbidden("ticket has no order")
        payments.refund(store, order["customer_id"], ticket["price_cents"],
                        order["id"])
        if all(store.get("tickets", t)["status"] == "refunded"
               for t in order["ticket_ids"]):
            order["status"] = "refunded"
            store.put("orders", order)
        return ticket
