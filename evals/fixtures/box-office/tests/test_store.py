import threading
import unittest

from boxoffice import clock
from boxoffice.store import Store


class StoreTest(unittest.TestCase):
    def setUp(self):
        clock.freeze("2027-03-01T10:00:00Z")
        self.addCleanup(clock.freeze, None)
        self.store = Store()

    def test_put_get_and_all(self):
        self.store.put("things", {"id": "a", "n": 1})
        self.store.put("things", {"id": "b", "n": 2})
        self.assertEqual(self.store.get("things", "a")["n"], 1)
        self.assertEqual(len(self.store.all("things")), 2)

    def test_reads_return_copies(self):
        self.store.put("things", {"id": "a", "n": 1})
        row = self.store.get("things", "a")
        row["n"] = 99
        self.assertEqual(self.store.get("things", "a")["n"], 1)

    def test_missing_record_is_none(self):
        self.assertIsNone(self.store.get("things", "nope"))
        self.assertEqual(self.store.all("nothing"), [])

    def test_ids_count_up_per_prefix(self):
        self.assertEqual(self.store.next_id("a"), "a_1")
        self.assertEqual(self.store.next_id("a"), "a_2")
        self.assertEqual(self.store.next_id("b"), "b_1")

    def test_delete(self):
        self.store.put("things", {"id": "a"})
        self.store.delete("things", "a")
        self.assertIsNone(self.store.get("things", "a"))

    def test_every_write_is_logged(self):
        self.store.put("things", {"id": "a"})
        self.store.put("things", {"id": "a", "n": 2})
        self.store.delete("things", "a")
        actions = [e["action"] for e in self.store.audit_entries()]
        self.assertEqual(actions, ["create", "update", "delete"])

    def test_audit_entries_filter_by_collection(self):
        self.store.put("things", {"id": "a"})
        self.store.put("others", {"id": "b"})
        self.assertEqual(len(self.store.audit_entries("others")), 1)

    def test_audit_entries_carry_the_clock_time(self):
        self.store.put("things", {"id": "a"})
        self.assertEqual(self.store.audit_entries()[0]["at"],
                         "2027-03-01T10:00:00Z")

    def test_dump_and_load(self):
        self.store.put("things", {"id": "a", "n": 1})
        self.store.next_id("x")
        copy = Store.load(self.store.dump())
        self.assertEqual(copy.get("things", "a")["n"], 1)
        self.assertEqual(copy.next_id("x"), "x_2")

    def test_parallel_counters_stay_exact(self):
        self.store.put("c", {"id": "c", "n": 0})

        def bump():
            for _ in range(50):
                with self.store.transaction():
                    row = self.store.get("c", "c")
                    row["n"] += 1
                    self.store.put("c", row)

        threads = [threading.Thread(target=bump) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(self.store.get("c", "c")["n"], 400)


if __name__ == "__main__":
    unittest.main()
