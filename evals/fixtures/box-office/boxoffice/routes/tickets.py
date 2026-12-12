"""Ticket routes."""
from .. import authz, orders, tickets
from ..router import route


def _view(ticket):
    keys = ("id", "code", "event_id", "owner_id", "price_cents", "status")
    return {k: ticket[k] for k in keys}


@route("GET", "/tickets")
def list_mine(ctx, params):
    rows = tickets.list_for_owner(ctx["store"], ctx["customer"]["id"])
    return 200, {"tickets": [_view(t) for t in rows]}


@route("GET", "/tickets/lookup")
def lookup(ctx, params):
    ticket = tickets.find_by_code(ctx["store"], params.get("code"))
    authz.require_ticket_access(ctx, ticket["id"])
    return 200, _view(ticket)


@route("POST", "/tickets/refund")
def refund(ctx, params):
    ticket_id = params.get("ticket_id")
    authz.require_ticket_access(ctx, ticket_id)
    ticket = orders.refund_ticket(ctx["store"], ticket_id)
    return 200, _view(ticket)


@route("POST", "/tickets/check-in")
def check_in(ctx, params):
    authz.require_staff(ctx)
    ticket = tickets.check_in(ctx["store"], params.get("ticket_id"))
    return 200, _view(ticket)
