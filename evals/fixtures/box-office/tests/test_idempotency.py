from tests.helpers import AppCase


class IdempotencyTest(AppCase):
    def order_params(self, quantity=1):
        return {"event_id": self.event["id"], "quantity": quantity}

    def test_post_without_a_key_is_refused(self):
        status, body = self.call("POST", "/orders", self.ann, key=None,
                                 params=self.order_params())
        self.assertEqual(status, 400)
        self.assertIn("idempotency", body["error"])
        self.assertEqual(self.store.all("orders"), [])

    def test_every_non_read_route_needs_a_key(self):
        t = self.buy(self.ann)["ticket_ids"][0]
        cases = [
            ("POST", "/orders", self.ann, self.order_params()),
            ("POST", "/tickets/refund", self.ann, {"ticket_id": t}),
            ("POST", "/tickets/check-in", self.staff, {"ticket_id": t}),
            ("POST", "/customers/delete", self.bob, {}),
            ("POST", "/events", self.staff, {}),
            ("POST", "/customers", None, {}),
        ]
        for method, path, who, params in cases:
            status, _ = self.call(method, path, who, key=None, params=params)
            self.assertEqual(status, 400, path)

    def test_reads_need_no_key(self):
        status, _ = self.call("GET", "/me", self.ann, key=None)
        self.assertEqual(status, 200)

    def test_same_key_replays_the_stored_response(self):
        first = self.call("POST", "/orders", self.ann, key="k",
                          params=self.order_params())
        second = self.call("POST", "/orders", self.ann, key="k",
                           params=self.order_params())
        self.assertEqual(first[0], 201)
        self.assertEqual(first, second)
        self.assertEqual(len(self.store.all("orders")), 1)
        self.assertEqual(len(self.store.all("tickets")), 1)

    def test_new_key_runs_again(self):
        self.call("POST", "/orders", self.ann, key="k1",
                  params=self.order_params())
        self.call("POST", "/orders", self.ann, key="k2",
                  params=self.order_params())
        self.assertEqual(len(self.store.all("orders")), 2)

    def test_same_key_with_other_input_is_refused(self):
        self.call("POST", "/orders", self.ann, key="k",
                  params=self.order_params(1))
        status, _ = self.call("POST", "/orders", self.ann, key="k",
                              params=self.order_params(2))
        self.assertEqual(status, 422)
        self.assertEqual(len(self.store.all("orders")), 1)

    def test_keys_belong_to_one_customer(self):
        self.call("POST", "/orders", self.ann, key="k",
                  params=self.order_params())
        status, _ = self.call("POST", "/orders", self.bob, key="k",
                              params=self.order_params())
        self.assertEqual(status, 201)
        self.assertEqual(len(self.store.all("orders")), 2)

    def test_keys_belong_to_one_route(self):
        order = self.buy(self.ann)
        self.call("POST", "/orders", self.ann, key="k",
                  params=self.order_params())
        status, _ = self.call("POST", "/tickets/refund", self.ann, key="k",
                              params={"ticket_id": order["ticket_ids"][0]})
        self.assertEqual(status, 200)

    def test_failed_calls_are_not_stored(self):
        small = self.make_event(capacity=1)
        params = {"event_id": small["id"], "quantity": 2}
        first = self.call("POST", "/orders", self.ann, key="k", params=params)
        self.assertEqual(first[0], 409)
        params["quantity"] = 1
        again = self.call("POST", "/orders", self.ann, key="k", params=params)
        self.assertEqual(again[0], 201)
        replay = self.call("POST", "/orders", self.ann, key="k",
                           params=params)
        self.assertEqual(replay, again)

    def test_replayed_refund_pays_once(self):
        order = self.buy(self.ann, 2)
        params = {"ticket_id": order["ticket_ids"][0]}
        for _ in range(3):
            status, _ = self.call("POST", "/tickets/refund", self.ann,
                                  key="r", params=params)
            self.assertEqual(status, 200)
        refunds = [p for p in self.store.all("payments")
                   if p["kind"] == "refund"]
        self.assertEqual(len(refunds), 1)

    def test_empty_key_counts_as_missing(self):
        status, _ = self.call("POST", "/orders", self.ann, key="",
                              params=self.order_params())
        self.assertEqual(status, 400)
