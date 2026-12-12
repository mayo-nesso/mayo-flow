from boxoffice import clock, codes, events, tickets
from boxoffice.errors import BadRequest, Conflict, NotFound

from tests.helpers import AppCase


class TicketsTest(AppCase):
    def issue(self, owner=None, event=None):
        event = event or self.event
        return tickets.issue_ticket(self.store, event,
                                    (owner or self.ann)["id"],
                                    event["price_cents"])

    def test_issue_sets_fields(self):
        t = self.issue()
        self.assertEqual(t["status"], "valid")
        self.assertEqual(t["owner_id"], self.ann["id"])
        self.assertEqual(t["price_cents"], 2500)
        self.assertEqual(t["issued_at"], "2027-03-01T10:00:00Z")

    def test_new_tickets_get_new_format_codes(self):
        t = self.issue()
        self.assertFalse(codes.parse_code(t["code"])["legacy"])

    def test_sequence_counts_up_per_event(self):
        other = self.make_event()
        a, b = self.issue(), self.issue()
        c = self.issue(event=other)
        self.assertEqual((a["seq"], b["seq"], c["seq"]), (1, 2, 1))

    def test_sequence_continues_after_old_tickets(self):
        self.legacy(self.ann, seq=1)
        self.legacy(self.ann, seq=2)
        self.assertEqual(self.issue()["seq"], 3)

    def test_issue_needs_integer_cents(self):
        with self.assertRaises(BadRequest):
            tickets.issue_ticket(self.store, self.event, self.ann["id"], 9.5)

    def test_find_by_new_code(self):
        t = self.issue()
        self.assertEqual(tickets.find_by_code(self.store, t["code"])["id"],
                         t["id"])

    def test_find_by_old_code(self):
        t = self.legacy(self.ann, seq=4)
        number = self.event["number"]
        found = tickets.find_by_code(self.store, f"BO{number}/0004")
        self.assertEqual(found["id"], t["id"])

    def test_old_code_ticket_is_found_by_its_new_format_code(self):
        t = self.legacy(self.ann, seq=4)
        code = codes.make_code(self.event["number"], 4)
        self.assertEqual(tickets.find_by_code(self.store, code)["id"],
                         t["id"])

    def test_find_unknown_code(self):
        with self.assertRaises(NotFound):
            tickets.find_by_code(self.store, codes.make_code(9, 9))

    def test_find_bad_code(self):
        with self.assertRaises(BadRequest):
            tickets.find_by_code(self.store, "nonsense")

    def test_list_for_owner(self):
        a, b = self.issue(), self.issue(owner=self.bob)
        ids = [t["id"] for t in tickets.list_for_owner(self.store,
                                                      self.ann["id"])]
        self.assertEqual(ids, [a["id"]])
        self.assertNotIn(b["id"], ids)

    def test_list_for_event_is_in_sequence_order(self):
        self.issue()
        self.issue()
        seqs = [t["seq"] for t in tickets.list_for_event(self.store,
                                                         self.event["id"])]
        self.assertEqual(seqs, [1, 2])

    def test_check_in(self):
        t = self.issue()
        self.assertEqual(tickets.check_in(self.store, t["id"])["status"],
                         "used")
        with self.assertRaises(Conflict):
            tickets.check_in(self.store, t["id"])

    def test_refund_frees_the_seat(self):
        t = self.issue()
        self.assertEqual(events.sold_count(self.store, self.event["id"]), 1)
        refunded = tickets.refund_ticket(self.store, t["id"])
        self.assertEqual(refunded["status"], "refunded")
        self.assertIsNone(refunded["owner_id"])
        self.assertEqual(events.sold_count(self.store, self.event["id"]), 0)

    def test_refund_twice_fails(self):
        t = self.issue()
        tickets.refund_ticket(self.store, t["id"])
        with self.assertRaises(Conflict):
            tickets.refund_ticket(self.store, t["id"])

    def test_refund_after_the_start_fails(self):
        t = self.issue()
        clock.freeze("2027-04-01T20:00:00Z")
        with self.assertRaises(Conflict):
            tickets.refund_ticket(self.store, t["id"])

    def test_refund_of_a_used_ticket_fails(self):
        t = self.issue()
        tickets.check_in(self.store, t["id"])
        with self.assertRaises(Conflict):
            tickets.refund_ticket(self.store, t["id"])

    def test_get_unknown_ticket(self):
        with self.assertRaises(NotFound):
            tickets.get_ticket(self.store, "tkt_404")
