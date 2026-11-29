import unittest

from boxoffice import codes
from boxoffice.errors import BadRequest


class CodesTest(unittest.TestCase):
    def test_make_and_parse_round_trip(self):
        code = codes.make_code(7, 12)
        parsed = codes.parse_code(code)
        self.assertEqual(parsed, {"event_no": 7, "seq": 12, "legacy": False})

    def test_code_shape(self):
        code = codes.make_code(7, 12)
        self.assertRegex(code, r"^T-0007-00012-[A-Z]$")

    def test_old_codes_still_parse(self):
        parsed = codes.parse_code("BO7/0012")
        self.assertEqual(parsed, {"event_no": 7, "seq": 12, "legacy": True})

    def test_old_and_new_codes_name_the_same_ticket(self):
        old = codes.parse_code("BO3/0005")
        new = codes.parse_code(codes.make_code(3, 5))
        self.assertEqual((old["event_no"], old["seq"]),
                         (new["event_no"], new["seq"]))

    def test_wrong_check_letter_is_rejected(self):
        good = codes.make_code(7, 12)
        bad = good[:-1] + ("A" if good[-1] != "A" else "B")
        with self.assertRaises(BadRequest):
            codes.parse_code(bad)

    def test_garbage_is_rejected(self):
        for text in ("", None, "T-1-2-A", "BO7-12", "bo7/0012", "BO7/12"):
            with self.assertRaises(BadRequest):
                codes.parse_code(text)


if __name__ == "__main__":
    unittest.main()
