"""Replay of stored responses for repeated requests."""
import hashlib
import json

from . import clock
from .errors import BadRequest, Unprocessable


def _fingerprint(params):
    text = json.dumps(params, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


def _record_id(ctx, route_name):
    return f"{ctx['actor']}|{route_name}|{ctx['idempotency_key']}"


def run_once(ctx, route_name, params, call):
    """Run `call` once per key. A repeat gets the stored response."""
    key = ctx.get("idempotency_key")
    if not key:
        raise BadRequest("idempotency key required")
    store = ctx["store"]
    with store.transaction():
        record_id = _record_id(ctx, route_name)
        stored = store.get("idempotency", record_id)
        fingerprint = _fingerprint(params)
        if stored is not None:
            if stored["fingerprint"] != fingerprint:
                raise Unprocessable("key was used with different input")
            return stored["status"], stored["body"]
        status, body = call()
        store.put("idempotency", {
            "id": record_id,
            "fingerprint": fingerprint,
            "status": status,
            "body": body,
            "at": clock.now_iso(),
        })
        return status, body
