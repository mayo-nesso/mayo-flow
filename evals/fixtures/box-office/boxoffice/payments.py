"""A payment ledger. Every entry is a charge or a refund, in cents."""
from . import clock
from .money import require_cents


def _record(store, kind, customer_id, amount_cents, reference):
    require_cents(amount_cents)
    entry = {
        "id": store.next_id("pay"),
        "kind": kind,
        "customer_id": customer_id,
        "amount_cents": amount_cents,
        "reference": reference,
        "at": clock.now_iso(),
    }
    return store.put("payments", entry)


def charge(store, customer_id, amount_cents, reference):
    return _record(store, "charge", customer_id, amount_cents, reference)


def refund(store, customer_id, amount_cents, reference):
    return _record(store, "refund", customer_id, amount_cents, reference)


def net_spent_cents(store, customer_id):
    total = 0
    for entry in store.all("payments"):
        if entry["customer_id"] != customer_id:
            continue
        total += entry["amount_cents"] if entry["kind"] == "charge" \
            else -entry["amount_cents"]
    return total


def entries_for(store, reference):
    return [p for p in store.all("payments") if p["reference"] == reference]
