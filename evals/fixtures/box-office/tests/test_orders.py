import threading

from boxoffice import clock, events, orders, payments, tickets
from boxoffice.errors import BadRequest, Conflict, NotFound

from tests.helpers import AppCase


class OrdersTest(AppCase):
    def test_order_totals_use_the_fee(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 3)
        self.assertEqual(order["subtotal_cents"], 7500)
        self.assertEqual(order["fee_cents"], 563)
        self.assertEqual(order["total_cents"], 8063)

    def test_order_amounts_are_ints(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 2)
        for key in ("subtotal_cents", "fee_cents", "total_cents"):
            self.assertIs(type(order[key]), int)

    def test_order_issues_tickets_to_the_buyer(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 2)
        owners = {tickets.get_ticket(self.store, t)["owner_id"]
                  for t in order["ticket_ids"]}
        self.assertEqual(owners, {self.ann["id"]})
        self.assertEqual(len(order["ticket_ids"]), 2)

    def test_order_charges_the_total(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 1)
        self.assertEqual(payments.net_spent_cents(self.store,
                                                  self.ann["id"]),
                         order["total_cents"])

    def test_quantity_limits(self):
        for bad in (0, 9, -1, 1.5, "2", None):
            with self.assertRaises(BadRequest):
                orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], bad)

    def test_sold_out(self):
        small = self.make_event(capacity=2)
        orders.create_order(self.store, self.ann["id"], small["id"], 2)
        with self.assertRaises(Conflict):
            orders.create_order(self.store, self.bob["id"], small["id"], 1)

    def test_old_tickets_count_against_capacity(self):
        small = self.make_event(capacity=2)
        self.legacy(self.ann, seq=1, event=small)
        orders.create_order(self.store, self.bob["id"], small["id"], 1)
        with self.assertRaises(Conflict):
            orders.create_order(self.store, self.bob["id"], small["id"], 1)

    def test_no_sales_after_the_start(self):
        clock.freeze("2027-04-02T00:00:00Z")
        with self.assertRaises(Conflict):
            orders.create_order(self.store, self.ann["id"],
                                self.event["id"], 1)

    def test_unknown_event(self):
        with self.assertRaises(NotFound):
            orders.create_order(self.store, self.ann["id"], "evt_404", 1)

    def test_failed_order_leaves_nothing_behind(self):
        small = self.make_event(capacity=1)
        with self.assertRaises(Conflict):
            orders.create_order(self.store, self.ann["id"], small["id"], 2)
        self.assertEqual(self.store.all("orders"), [])
        self.assertEqual(self.store.all("payments"), [])

    def test_parallel_buyers_cannot_oversell(self):
        small = self.make_event(capacity=5)

        def buy(who):
            try:
                orders.create_order(self.store, who["id"], small["id"], 1)
            except Conflict:
                pass

        threads = [threading.Thread(target=buy, args=(self.ann,))
                   for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(events.sold_count(self.store, small["id"]), 5)

    def test_refund_pays_back_the_face_price_only(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 2)
        orders.refund_ticket(self.store, order["ticket_ids"][0])
        spent = payments.net_spent_cents(self.store, self.ann["id"])
        self.assertEqual(spent, order["total_cents"] - 2500)

    def test_refunding_every_ticket_closes_the_order(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 2)
        orders.refund_ticket(self.store, order["ticket_ids"][0])
        self.assertEqual(orders.get_order(self.store, order["id"])["status"],
                         "paid")
        orders.refund_ticket(self.store, order["ticket_ids"][1])
        self.assertEqual(orders.get_order(self.store, order["id"])["status"],
                         "refunded")

    def test_refund_of_an_old_ticket(self):
        t = self.legacy(self.ann)
        orders.refund_ticket(self.store, t["id"])
        self.assertEqual(payments.net_spent_cents(self.store,
                                                  self.ann["id"]), 0)

    def test_list_for_customer(self):
        a = orders.create_order(self.store, self.ann["id"],
                                self.event["id"], 1)
        orders.create_order(self.store, self.bob["id"], self.event["id"], 1)
        got = orders.list_for_customer(self.store, self.ann["id"])
        self.assertEqual([o["id"] for o in got], [a["id"]])

    def test_order_of_ticket(self):
        order = orders.create_order(self.store, self.ann["id"],
                                    self.event["id"], 1)
        found = orders.order_of_ticket(self.store, order["ticket_ids"][0])
        self.assertEqual(found["id"], order["id"])

    def test_unknown_order(self):
        with self.assertRaises(NotFound):
            orders.get_order(self.store, "ord_404")
