"""Order routes."""
from .. import orders
from ..errors import Forbidden
from ..router import route


@route("POST", "/orders")
def create(ctx, params):
    order = orders.create_order(
        ctx["store"], ctx["customer"]["id"], params.get("event_id"),
        params.get("quantity"))
    return 201, order


@route("GET", "/orders")
def list_mine(ctx, params):
    rows = orders.list_for_customer(ctx["store"], ctx["customer"]["id"])
    return 200, {"orders": rows}


@route("GET", "/orders/show")
def show(ctx, params):
    order = orders.get_order(ctx["store"], params.get("order_id"))
    if order["customer_id"] != ctx["customer"]["id"]:
        raise Forbidden("not your order")
    return 200, order
