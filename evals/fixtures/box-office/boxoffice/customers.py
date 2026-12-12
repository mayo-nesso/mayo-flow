"""Customers. A removed customer keeps its row and gets `deleted_at`."""
from . import clock
from .errors import BadRequest, Conflict, NotFound

ROLES = ("customer", "staff")


def create_customer(store, name, email, role="customer"):
    if not name or "@" not in (email or ""):
        raise BadRequest("name and a valid email are required")
    if role not in ROLES:
        raise BadRequest("unknown role")
    if find_by_email(store, email) is not None:
        raise Conflict("email already in use")
    customer = {
        "id": store.next_id("cus"),
        "name": name,
        "email": email.lower(),
        "role": role,
        "created_at": clock.now_iso(),
        "deleted_at": None,
    }
    return store.put("customers", customer)


def get_customer(store, customer_id):
    return store.get("customers", customer_id)


def get_active_customer(store, customer_id):
    customer = get_customer(store, customer_id)
    if customer is None or customer["deleted_at"] is not None:
        return None
    return customer


def require_active_customer(store, customer_id):
    customer = get_active_customer(store, customer_id)
    if customer is None:
        raise NotFound("customer not found")
    return customer


def find_by_email(store, email):
    wanted = (email or "").lower()
    for customer in store.all("customers"):
        if customer["email"] == wanted and customer["deleted_at"] is None:
            return customer
    return None


def list_customers(store):
    rows = [c for c in store.all("customers") if c["deleted_at"] is None]
    return sorted(rows, key=lambda c: c["created_at"])


def soft_delete_customer(store, customer_id):
    customer = require_active_customer(store, customer_id)
    customer["deleted_at"] = clock.now_iso()
    return store.put("customers", customer)
