"""Who is calling, and what they may touch."""
from . import cache, customers
from .errors import Forbidden, Unauthorized


def authenticate(ctx):
    """The active customer behind ctx["actor"]."""
    actor_id = ctx.get("actor")
    if actor_id is None:
        raise Unauthorized("sign in first")
    customer = customers.get_active_customer(ctx["store"], actor_id)
    if customer is None:
        raise Unauthorized("unknown customer")
    return customer


def is_staff(customer):
    return customer["role"] == "staff"


def require_staff(ctx):
    if not is_staff(ctx["customer"]):
        raise Forbidden("staff only")


def can_act_on_ticket(store, customer, ticket_id):
    row = cache.owner_cache(store).snapshot(ticket_id)
    if row is None:
        return False
    if is_staff(customer):
        return True
    return row["owner_id"] == customer["id"]


def require_ticket_access(ctx, ticket_id):
    if not can_act_on_ticket(ctx["store"], ctx["customer"], ticket_id):
        raise Forbidden("not allowed to act on this ticket")
