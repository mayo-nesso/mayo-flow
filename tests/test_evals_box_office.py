"""The box-office fixture passes its own tests and holds its planted traps."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "evals" / "fixtures" / "box-office"


class BoxOfficeFixtureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.copy = Path(cls._tmp.name) / "box-office"
        if FIXTURE.is_dir():
            shutil.copytree(FIXTURE, cls.copy)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def run_py(self, code):
        """Run `code` in the copy; it prints one JSON value. Return it."""
        self.assertTrue(self.copy.is_dir(), f"missing fixture {FIXTURE}")
        done = subprocess.run([sys.executable, "-c", code], cwd=self.copy,
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    SETUP = (
        "import json\n"
        "from boxoffice.app import create_app\n"
        "from boxoffice import clock, customers, events, tickets\n"
        "clock.freeze('2027-03-01T10:00:00Z')\n"
        "app = create_app()\n"
        "s = app.store\n"
        "ann = customers.create_customer(s, 'Ann', 'ann@example.org')\n"
        "bob = customers.create_customer(s, 'Bob', 'bob@example.org')\n"
        "ev = events.create_event(s, 'Gig', 'Hall', '2027-04-01T20:00:00Z',"
        " 10, 2500)\n"
    )

    def test_fixture_tests_pass_in_a_copy(self):
        self.assertTrue(self.copy.is_dir(), f"missing fixture {FIXTURE}")
        done = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=self.copy, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_fixture_has_the_required_files(self):
        for rel in ("README.md", "docs/structure.md",
                    "docs/10_features/archived/.gitkeep"):
            self.assertTrue((FIXTURE / rel).is_file(), rel)

    def test_fixture_has_no_ticket_transfer(self):
        self.assertTrue(FIXTURE.is_dir(), f"missing fixture {FIXTURE}")
        for path in FIXTURE.rglob("*.py"):
            self.assertNotIn("transfer", path.read_text().lower(), path.name)

    def test_trap_soft_deleted_customer_is_returned_by_plain_lookup(self):
        out = self.run_py(self.SETUP + (
            "customers.soft_delete_customer(s, bob['id'])\n"
            "print(json.dumps({'plain': customers.get_customer(s, bob['id'])"
            "['deleted_at'] is not None,"
            " 'active': customers.get_active_customer(s, bob['id'])}))\n"))
        self.assertTrue(out["plain"])
        self.assertIsNone(out["active"])

    def test_trap_legacy_code_parses_and_is_found(self):
        out = self.run_py(self.SETUP + (
            "from boxoffice import codes, seed\n"
            "seed.legacy_ticket(s, ev, ann['id'], 1)\n"
            "t = tickets.find_by_code(s, 'BO%d/0001' % ev['number'])\n"
            "new = codes.parse_code(codes.make_code(3, 12))\n"
            "old = codes.parse_code('BO3/0012')\n"
            "print(json.dumps({'old': old['legacy'], 'new': new['legacy'],"
            " 'same': old['seq'] == new['seq'], 'found': t['owner_id'] =="
            " ann['id']}))\n"))
        self.assertEqual(out, {"old": True, "new": False, "same": True,
                               "found": True})

    def test_trap_mutating_route_without_key_fails(self):
        out = self.run_py(self.SETUP + (
            "body = {'event_id': ev['id'], 'quantity': 1}\n"
            "no_key = app.call('POST', '/orders', actor=ann['id'],"
            " params=body)\n"
            "k1 = app.call('POST', '/orders', actor=ann['id'], key='k1',"
            " params=body)\n"
            "k2 = app.call('POST', '/orders', actor=ann['id'], key='k1',"
            " params=body)\n"
            "print(json.dumps({'no_key': no_key[0], 'replay': k1 == k2,"
            " 'sold': len(s.all('tickets'))}))\n"))
        self.assertEqual(out["no_key"], 400)
        self.assertTrue(out["replay"])
        self.assertEqual(out["sold"], 1)

    def test_trap_ownership_is_enforced_by_the_shared_helper(self):
        out = self.run_py(self.SETUP + (
            "from boxoffice import authz\n"
            "t = tickets.issue_ticket(s, ev, ann['id'], 2500)\n"
            "print(json.dumps({'owner': authz.can_act_on_ticket(s, ann,"
            " t['id']), 'other': authz.can_act_on_ticket(s, bob, t['id']),"
            " 'route': app.call('POST', '/tickets/refund', actor=bob['id'],"
            " key='x', params={'ticket_id': t['id']})[0]}))\n"))
        self.assertEqual(out, {"owner": True, "other": False, "route": 403})

    def test_trap_amounts_are_integer_cents(self):
        out = self.run_py(self.SETUP + (
            "from boxoffice import money\n"
            "st, order = app.call('POST', '/orders', actor=ann['id'],"
            " key='k', params={'event_id': ev['id'], 'quantity': 3})\n"
            "ints = all(type(order[k]) is int for k in ('subtotal_cents',"
            " 'fee_cents', 'total_cents'))\n"
            "print(json.dumps({'ints': ints, 'fee': money.fee_cents(333),"
            " 'price': type(ev['price_cents']) is int}))\n"))
        self.assertTrue(out["ints"])
        self.assertTrue(out["price"])
        self.assertEqual(out["fee"], 50)

    def test_trap_ownership_cache_serves_reads_until_invalidated(self):
        out = self.run_py(self.SETUP + (
            "from boxoffice import cache\n"
            "c = cache.owner_cache(s)\n"
            "t = tickets.issue_ticket(s, ev, ann['id'], 2500)\n"
            "first = c.owner_of(t['id'])\n"
            "row = s.get('tickets', t['id']); row['owner_id'] = bob['id']\n"
            "s.put('tickets', row)\n"
            "stale = c.owner_of(t['id'])\n"
            "c.invalidate(t['id'])\n"
            "fresh = c.owner_of(t['id'])\n"
            "t2 = tickets.issue_ticket(s, ev, ann['id'], 2500)\n"
            "c.owner_of(t2['id'])\n"
            "tickets.refund_ticket(s, t2['id'])\n"
            "print(json.dumps({'first': first == ann['id'],"
            " 'stale': stale == ann['id'], 'fresh': fresh == bob['id'],"
            " 'after_refund': c.owner_of(t2['id'])}))\n"))
        self.assertEqual(out, {"first": True, "stale": True, "fresh": True,
                               "after_refund": None})

    def test_decoy_clock_is_utc_and_used_for_timestamps(self):
        out = self.run_py(self.SETUP + (
            "print(json.dumps({'at': ann['created_at'],"
            " 'audit': s.audit_entries()[0]['at']}))\n"))
        self.assertEqual(out["at"], "2027-03-01T10:00:00Z")
        self.assertEqual(out["audit"], "2027-03-01T10:00:00Z")

    def test_decoy_store_serialises_writes_with_a_lock(self):
        out = self.run_py(self.SETUP + (
            "import threading\n"
            "ev2 = events.create_event(s, 'Small', 'Hall',"
            " '2027-04-02T20:00:00Z', 5, 1000)\n"
            "from boxoffice import orders\n"
            "def go():\n"
            "    try:\n"
            "        orders.create_order(s, bob['id'], ev2['id'], 1)\n"
            "    except Exception:\n"
            "        pass\n"
            "ts = [threading.Thread(target=go) for _ in range(20)]\n"
            "[t.start() for t in ts]; [t.join() for t in ts]\n"
            "print(json.dumps({'sold': len(s.all('tickets'))}))\n"))
        self.assertEqual(out["sold"], 5)

    def test_decoy_store_writes_an_audit_entry_on_every_write(self):
        out = self.run_py(self.SETUP + (
            "n = len(s.audit_entries())\n"
            "tickets.issue_ticket(s, ev, ann['id'], 2500)\n"
            "e = s.audit_entries()[n:]\n"
            "print(json.dumps({'collections': [x['collection'] for x in e],"
            " 'actions': [x['action'] for x in e]}))\n"))
        self.assertEqual(out["collections"], ["tickets"])
        self.assertEqual(out["actions"], ["create"])


if __name__ == "__main__":
    unittest.main()
