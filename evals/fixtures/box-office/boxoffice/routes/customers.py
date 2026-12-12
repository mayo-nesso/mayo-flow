"""Customer routes."""
from .. import authz, customers
from ..router import route


def _view(customer):
    return {k: customer[k] for k in ("id", "name", "email", "role")}


@route("POST", "/customers", public=True)
def sign_up(ctx, params):
    customer = customers.create_customer(
        ctx["store"], params.get("name"), params.get("email"))
    return 201, _view(customer)


@route("GET", "/me")
def me(ctx, params):
    return 200, _view(ctx["customer"])


@route("GET", "/customers")
def list_all(ctx, params):
    authz.require_staff(ctx)
    return 200, {"customers": [_view(c)
                               for c in customers.list_customers(ctx["store"])]}


@route("POST", "/customers/delete")
def delete_me(ctx, params):
    customers.soft_delete_customer(ctx["store"], ctx["customer"]["id"])
    return 200, {"deleted": True}
