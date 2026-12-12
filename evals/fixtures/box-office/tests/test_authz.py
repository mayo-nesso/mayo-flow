from boxoffice import authz, customers, tickets
from boxoffice.errors import Forbidden, Unauthorized

from tests.helpers import AppCase


class AuthzTest(AppCase):
    def ticket_of(self, owner):
        return tickets.issue_ticket(self.store, self.event, owner["id"],
                                    self.event["price_cents"])

    def test_owner_may_act(self):
        t = self.ticket_of(self.ann)
        self.assertTrue(authz.can_act_on_ticket(self.store, self.ann,
                                                t["id"]))

    def test_other_customer_may_not_act(self):
        t = self.ticket_of(self.ann)
        self.assertFalse(authz.can_act_on_ticket(self.store, self.bob,
                                                 t["id"]))

    def test_staff_may_act_on_any_ticket(self):
        t = self.ticket_of(self.ann)
        self.assertTrue(authz.can_act_on_ticket(self.store, self.staff,
                                                t["id"]))

    def test_unknown_ticket_is_refused_for_everyone(self):
        self.assertFalse(authz.can_act_on_ticket(self.store, self.staff,
                                                 "tkt_404"))

    def test_refunded_ticket_has_no_owner_to_act(self):
        t = self.ticket_of(self.ann)
        tickets.refund_ticket(self.store, t["id"])
        self.assertFalse(authz.can_act_on_ticket(self.store, self.ann,
                                                 t["id"]))

    def test_require_raises_forbidden(self):
        t = self.ticket_of(self.ann)
        ctx = {"store": self.store, "customer": self.bob}
        with self.assertRaises(Forbidden):
            authz.require_ticket_access(ctx, t["id"])
        ctx["customer"] = self.ann
        authz.require_ticket_access(ctx, t["id"])

    def test_authenticate_needs_an_actor(self):
        with self.assertRaises(Unauthorized):
            authz.authenticate({"store": self.store, "actor": None})

    def test_authenticate_rejects_deleted_and_unknown(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        for actor in (self.bob["id"], "cus_404"):
            with self.assertRaises(Unauthorized):
                authz.authenticate({"store": self.store, "actor": actor})

    def test_authenticate_returns_the_customer(self):
        got = authz.authenticate({"store": self.store,
                                  "actor": self.ann["id"]})
        self.assertEqual(got["id"], self.ann["id"])

    def test_require_staff(self):
        with self.assertRaises(Forbidden):
            authz.require_staff({"customer": self.ann})
        authz.require_staff({"customer": self.staff})
