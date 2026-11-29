from boxoffice import clock, codes, seed
from boxoffice.app import create_app

from tests.helpers import AppCase


class RoutesTest(AppCase):
    def test_unknown_route(self):
        status, _ = self.call("GET", "/nope", self.ann)
        self.assertEqual(status, 404)

    def test_sign_up_is_public(self):
        status, body = self.call("POST", "/customers", None, params={
            "name": "Cy", "email": "cy@example.org"})
        self.assertEqual(status, 201)
        self.assertEqual(body["role"], "customer")
        self.assertNotIn("deleted_at", body)

    def test_sign_up_validation(self):
        status, _ = self.call("POST", "/customers", None, params={
            "name": "Cy", "email": "bad"})
        self.assertEqual(status, 400)

    def test_signed_out_calls_are_refused(self):
        status, _ = self.call("GET", "/tickets", None)
        self.assertEqual(status, 401)

    def test_me(self):
        status, body = self.call("GET", "/me", self.ann)
        self.assertEqual((status, body["name"]), (200, "Ann"))

    def test_customer_list_is_for_staff(self):
        self.assertEqual(self.call("GET", "/customers", self.ann)[0], 403)
        status, body = self.call("GET", "/customers", self.staff)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["customers"]), 3)

    def test_delete_me_removes_the_account(self):
        self.assertEqual(self.call("POST", "/customers/delete", self.bob)[0],
                         200)
        self.assertEqual(self.call("GET", "/me", self.bob)[0], 401)

    def test_events_listing_shows_remaining_seats(self):
        self.buy(self.ann, 3)
        status, body = self.call("GET", "/events", self.ann)
        self.assertEqual(status, 200)
        self.assertEqual(body["events"][0]["remaining"], 7)

    def test_event_show(self):
        status, body = self.call("GET", "/events/show", self.ann,
                                 params={"event_id": self.event["id"]})
        self.assertEqual((status, body["capacity"]), (200, 10))
        missing = self.call("GET", "/events/show", self.ann,
                            params={"event_id": "evt_404"})
        self.assertEqual(missing[0], 404)

    def test_creating_events_is_for_staff(self):
        params = {"name": "New", "venue": "Hall",
                  "starts_at": "2027-05-01T20:00:00Z", "capacity": 5,
                  "price_cents": 1000}
        self.assertEqual(self.call("POST", "/events", self.ann,
                                   params=params)[0], 403)
        status, body = self.call("POST", "/events", self.staff, params=params)
        self.assertEqual((status, body["remaining"]), (201, 5))

    def test_create_event_rejects_float_prices(self):
        params = {"name": "New", "venue": "Hall",
                  "starts_at": "2027-05-01T20:00:00Z", "capacity": 5,
                  "price_cents": 10.5}
        self.assertEqual(self.call("POST", "/events", self.staff,
                                   params=params)[0], 400)

    def test_buy_and_list_tickets(self):
        self.buy(self.ann, 2)
        status, body = self.call("GET", "/tickets", self.ann)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["tickets"]), 2)
        self.assertEqual(self.call("GET", "/tickets", self.bob)[1],
                         {"tickets": []})

    def test_order_views(self):
        order = self.buy(self.ann)
        status, mine = self.call("GET", "/orders", self.ann)
        self.assertEqual((status, len(mine["orders"])), (200, 1))
        shown = self.call("GET", "/orders/show", self.ann,
                          params={"order_id": order["id"]})
        self.assertEqual(shown[0], 200)
        other = self.call("GET", "/orders/show", self.bob,
                          params={"order_id": order["id"]})
        self.assertEqual(other[0], 403)

    def test_lookup_by_new_code(self):
        order = self.buy(self.ann)
        code = self.store.get("tickets", order["ticket_ids"][0])["code"]
        status, body = self.call("GET", "/tickets/lookup", self.ann,
                                 params={"code": code})
        self.assertEqual((status, body["owner_id"]), (200, self.ann["id"]))

    def test_lookup_by_old_code(self):
        self.legacy(self.ann, seq=7)
        code = f"BO{self.event['number']}/0007"
        status, body = self.call("GET", "/tickets/lookup", self.ann,
                                 params={"code": code})
        self.assertEqual((status, body["code"]), (200, code))

    def test_lookup_is_limited_to_the_holder_and_staff(self):
        order = self.buy(self.ann)
        code = self.store.get("tickets", order["ticket_ids"][0])["code"]
        self.assertEqual(self.call("GET", "/tickets/lookup", self.bob,
                                   params={"code": code})[0], 403)
        self.assertEqual(self.call("GET", "/tickets/lookup", self.staff,
                                   params={"code": code})[0], 200)

    def test_lookup_errors(self):
        self.assertEqual(self.call("GET", "/tickets/lookup", self.ann,
                                   params={"code": "junk"})[0], 400)
        self.assertEqual(self.call("GET", "/tickets/lookup", self.ann,
                                   params={"code": codes.make_code(9, 9)})[0],
                         404)

    def test_refund_by_the_holder(self):
        order = self.buy(self.ann)
        status, body = self.call("POST", "/tickets/refund", self.ann,
                                 params={"ticket_id": order["ticket_ids"][0]})
        self.assertEqual((status, body["status"]), (200, "refunded"))

    def test_refund_by_another_customer_is_refused(self):
        order = self.buy(self.ann)
        status, _ = self.call("POST", "/tickets/refund", self.bob,
                              params={"ticket_id": order["ticket_ids"][0]})
        self.assertEqual(status, 403)
        self.assertEqual(
            self.store.get("tickets", order["ticket_ids"][0])["status"],
            "valid")

    def test_refund_by_staff(self):
        order = self.buy(self.ann)
        status, _ = self.call("POST", "/tickets/refund", self.staff,
                              params={"ticket_id": order["ticket_ids"][0]})
        self.assertEqual(status, 200)

    def test_refund_of_an_unknown_ticket_is_refused(self):
        status, _ = self.call("POST", "/tickets/refund", self.ann,
                              params={"ticket_id": "tkt_404"})
        self.assertEqual(status, 403)

    def test_refund_after_the_start_conflicts(self):
        order = self.buy(self.ann)
        clock.freeze("2027-04-01T21:00:00Z")
        status, _ = self.call("POST", "/tickets/refund", self.ann,
                              params={"ticket_id": order["ticket_ids"][0]})
        self.assertEqual(status, 409)

    def test_check_in_is_for_staff(self):
        order = self.buy(self.ann)
        params = {"ticket_id": order["ticket_ids"][0]}
        self.assertEqual(self.call("POST", "/tickets/check-in", self.ann,
                                   params=params)[0], 403)
        status, body = self.call("POST", "/tickets/check-in", self.staff,
                                 params=params)
        self.assertEqual((status, body["status"]), (200, "used"))

    def test_demo_data_runs_through_the_routes(self):
        app = create_app()
        demo = seed.demo(app.store)
        status, body = app.call("GET", "/tickets", actor=demo["ann"]["id"])
        self.assertEqual(status, 200)
        self.assertEqual(len(body["tickets"]), 3)
