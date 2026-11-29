"""Shared test setup: an app with a frozen clock and a few records."""
import unittest

from boxoffice import clock, customers, events, seed
from boxoffice.app import create_app

NOW = "2027-03-01T10:00:00Z"
STARTS = "2027-04-01T20:00:00Z"


class AppCase(unittest.TestCase):
    def setUp(self):
        clock.freeze(NOW)
        self.addCleanup(clock.freeze, None)
        self.app = create_app()
        self.store = self.app.store
        self.ann = self.customer("Ann", "ann@example.org")
        self.bob = self.customer("Bob", "bob@example.org")
        self.staff = self.customer("Sam", "sam@example.org", role="staff")
        self.event = self.make_event()
        self.keys = 0

    def customer(self, name, email, role="customer"):
        return customers.create_customer(self.store, name, email, role)

    def make_event(self, capacity=10, price_cents=2500, starts_at=STARTS):
        return events.create_event(self.store, "Gig", "Hall", starts_at,
                                   capacity, price_cents)

    def legacy(self, owner, seq=1, event=None):
        return seed.legacy_ticket(self.store, event or self.event,
                                  owner["id"], seq)

    def call(self, method, path, who=None, key="auto", params=None):
        if key == "auto":
            self.keys += 1
            key = f"key-{self.keys}"
        actor = None if who is None else who["id"]
        return self.app.call(method, path, actor=actor, key=key,
                             params=params)

    def buy(self, who, quantity=1, event=None):
        status, order = self.call("POST", "/orders", who, params={
            "event_id": (event or self.event)["id"], "quantity": quantity})
        self.assertEqual(status, 201, order)
        return order
