import csv
import os
import tempfile
import unittest

from helpers import TODAY, check, ids, reg, row, text, write
from policyctl import register
from policyctl.findings import InputError


class RegisterTests(unittest.TestCase):
    def test_build_sorted(self):
        with tempfile.TemporaryDirectory() as d:
            write(os.path.join(d, "pol", "b.md"), text(policy_id="POL-002"))
            write(os.path.join(d, "pol", "a.md"), text(policy_id="POL-009"))
            write(os.path.join(d, "pol", "c.md"), text(fm=False))
            out = os.path.join(d, "register.csv")
            rows, skipped = register.build(os.path.join(d, "pol"), out)
            register.write(rows, out)
            self.assertEqual([r["policy_id"] for r in rows], ["POL-002", "POL-009"])
            self.assertEqual(len(skipped), 1)
            with open(out, newline="") as f:
                back = list(csv.DictReader(f))
            self.assertEqual(back[0]["path"], "pol/b.md")
            self.assertEqual(register.load(out).by_id("POL-009").path, "pol/a.md")

    def test_pc050(self):
        found = register.check(reg(row(path=__file__), row(line=3, path=__file__)))
        self.assertEqual(ids(found), ["PC050"])
        self.assertEqual(found[0].line, 3)

    def test_pc051(self):
        found = register.check(reg(row(path="no/such/file.md")))
        self.assertEqual(ids(found), ["PC051"])
        self.assertEqual(register.check(reg(row(path=os.path.abspath(__file__)))), [])

    def test_pc053(self):
        r = reg(row(version="2.0", status="draft", adopted_date="2025-01-01"))
        found = [f for f in check(text(), r) if f.id == "PC053"]
        self.assertEqual(len(found), 3)  # one finding per field
        self.assertIn("'2.0'", found[0].message)
        self.assertIn("'1.0'", found[0].message)
        self.assertEqual(ids(check(text(), reg(row()))), [])

    def test_bad_register_is_an_input_error(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.csv")
            write(p, "policy_id,title\nPOL-001,x\n")
            with self.assertRaises(InputError):
                register.load(p)

    def test_review_items(self):
        r = reg(row(policy_id="A", adopted_date="2024-01-15"),
                row(policy_id="B", adopted_date="2025-06-21"),
                row(policy_id="C", adopted_date="2026-05-01"),
                row(policy_id="D", status="draft"))
        items = register.review_items(r, TODAY, 60)
        self.assertEqual([(i["policy_id"], i["status"]) for i in items],
                         [("A", "OVERDUE"), ("B", "DUE SOON")])


if __name__ == "__main__":
    unittest.main()
