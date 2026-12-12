from boxoffice import customers
from boxoffice.errors import BadRequest, Conflict, NotFound

from tests.helpers import AppCase


class CustomersTest(AppCase):
    def test_create_sets_defaults(self):
        c = customers.create_customer(self.store, "Cy", "Cy@Example.org")
        self.assertEqual(c["email"], "cy@example.org")
        self.assertEqual(c["role"], "customer")
        self.assertIsNone(c["deleted_at"])
        self.assertEqual(c["created_at"], "2027-03-01T10:00:00Z")

    def test_create_validates_input(self):
        with self.assertRaises(BadRequest):
            customers.create_customer(self.store, "", "x@example.org")
        with self.assertRaises(BadRequest):
            customers.create_customer(self.store, "Cy", "no-at-sign")
        with self.assertRaises(BadRequest):
            customers.create_customer(self.store, "Cy", "c@example.org",
                                      role="admin")

    def test_email_must_be_unique(self):
        with self.assertRaises(Conflict):
            customers.create_customer(self.store, "Ann 2", "ANN@example.org")

    def test_soft_delete_keeps_the_row(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        row = customers.get_customer(self.store, self.bob["id"])
        self.assertEqual(row["deleted_at"], "2027-03-01T10:00:00Z")

    def test_active_lookup_skips_deleted_rows(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        self.assertIsNone(
            customers.get_active_customer(self.store, self.bob["id"]))
        self.assertIsNotNone(
            customers.get_active_customer(self.store, self.ann["id"]))

    def test_require_active_raises_for_deleted(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        with self.assertRaises(NotFound):
            customers.require_active_customer(self.store, self.bob["id"])

    def test_email_lookup_skips_deleted_rows(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        self.assertIsNone(customers.find_by_email(self.store,
                                                  "bob@example.org"))
        self.assertEqual(
            customers.find_by_email(self.store, "ANN@example.org")["id"],
            self.ann["id"])

    def test_deleted_email_can_be_used_again(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        again = customers.create_customer(self.store, "Bob 2",
                                          "bob@example.org")
        self.assertNotEqual(again["id"], self.bob["id"])

    def test_listing_skips_deleted_rows(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        names = [c["name"] for c in customers.list_customers(self.store)]
        self.assertEqual(names, ["Ann", "Sam"])

    def test_deleting_twice_fails(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        with self.assertRaises(NotFound):
            customers.soft_delete_customer(self.store, self.bob["id"])

    def test_deleted_customer_cannot_sign_in(self):
        customers.soft_delete_customer(self.store, self.bob["id"])
        status, _ = self.call("GET", "/me", self.bob)
        self.assertEqual(status, 401)

    def test_deleted_customer_cannot_buy(self):
        from boxoffice import orders
        customers.soft_delete_customer(self.store, self.bob["id"])
        with self.assertRaises(NotFound):
            orders.create_order(self.store, self.bob["id"],
                                self.event["id"], 1)
