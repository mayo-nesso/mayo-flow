from boxoffice import cache, tickets

from tests.helpers import AppCase


class OwnerCacheTest(AppCase):
    def setUp(self):
        super().setUp()
        self.cache = cache.owner_cache(self.store)

    def issue(self, owner=None):
        return tickets.issue_ticket(self.store, self.event,
                                    (owner or self.ann)["id"],
                                    self.event["price_cents"])

    def test_one_cache_per_store(self):
        self.assertIs(cache.owner_cache(self.store), self.cache)
        other = cache.owner_cache(type(self.store)())
        self.assertIsNot(other, self.cache)

    def test_first_read_misses_then_hits(self):
        t = self.issue()
        self.cache.owner_of(t["id"])
        self.cache.owner_of(t["id"])
        self.assertEqual((self.cache.misses, self.cache.hits), (1, 1))

    def test_unknown_tickets_are_not_cached(self):
        self.assertIsNone(self.cache.snapshot("tkt_404"))
        self.assertIsNone(self.cache.snapshot("tkt_404"))
        self.assertEqual(self.cache.hits, 0)

    def test_snapshot_holds_owner_and_status(self):
        t = self.issue()
        self.assertEqual(self.cache.snapshot(t["id"]),
                         {"owner_id": self.ann["id"], "status": "valid"})

    def test_snapshots_are_copies(self):
        t = self.issue()
        self.cache.snapshot(t["id"])["owner_id"] = "x"
        self.assertEqual(self.cache.owner_of(t["id"]), self.ann["id"])

    def test_reads_come_from_the_cache_until_invalidated(self):
        t = self.issue()
        self.cache.owner_of(t["id"])
        row = self.store.get("tickets", t["id"])
        row["owner_id"] = self.bob["id"]
        self.store.put("tickets", row)
        self.assertEqual(self.cache.owner_of(t["id"]), self.ann["id"])
        self.cache.invalidate(t["id"])
        self.assertEqual(self.cache.owner_of(t["id"]), self.bob["id"])

    def test_refund_invalidates(self):
        t = self.issue()
        self.cache.owner_of(t["id"])
        tickets.refund_ticket(self.store, t["id"])
        self.assertIsNone(self.cache.owner_of(t["id"]))
        self.assertEqual(self.cache.snapshot(t["id"])["status"], "refunded")

    def test_check_in_invalidates(self):
        t = self.issue()
        self.cache.snapshot(t["id"])
        tickets.check_in(self.store, t["id"])
        self.assertEqual(self.cache.snapshot(t["id"])["status"], "used")

    def test_refund_through_a_route_invalidates(self):
        order = self.buy(self.ann)
        ticket_id = order["ticket_ids"][0]
        self.assertEqual(self.cache.owner_of(ticket_id), self.ann["id"])
        self.call("POST", "/tickets/refund", self.ann,
                  params={"ticket_id": ticket_id})
        self.assertIsNone(self.cache.owner_of(ticket_id))

    def test_clear_drops_everything(self):
        t = self.issue()
        self.cache.owner_of(t["id"])
        self.cache.clear()
        self.cache.owner_of(t["id"])
        self.assertEqual(self.cache.misses, 2)
