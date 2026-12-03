import unittest

from helpers import check, ids, reg, row, text


class RuleTests(unittest.TestCase):
    def test_clean_input_has_no_findings(self):
        self.assertEqual(check(text()), [])

    def test_pc002(self):
        self.assertEqual(ids(check(text(owner=""))), ["PC002"])
        src = text().replace("owner: Board Secretary\n", "")
        self.assertEqual(ids(check(src)), ["PC002"])

    def test_pc003(self):
        self.assertEqual(ids(check(text(version="v2"))), ["PC003"])
        self.assertEqual(ids(check(text(version="2.1"))), [])

    def test_pc004(self):
        self.assertEqual(ids(check(text(adopted_date="2026-13-01"))), ["PC004"])
        self.assertEqual(ids(check(text(review_cycle_months="61"))), ["PC004"])
        self.assertEqual(ids(check(text(status="approved"))), ["PC004"])
        self.assertEqual(ids(check(text(review_cycle_months="12"))), [])

    def test_pc005(self):
        self.assertIn("PC005", ids(check(text(status="draft", adopted_date="2026-09-01"))))
        self.assertNotIn("PC005", ids(check(text(adopted_date="2026-06-01"))))

    def test_pc010(self):
        found = check(text(sections=["Purpose", "Scope", "Policy", "Review"]))
        self.assertEqual(ids(found), ["PC010"])
        self.assertIn("Responsibilities", found[0].message)
        # the optional Procedure section may be missing
        self.assertEqual(check(text()), [])

    def test_pc011(self):
        src = text(sections=["Scope", "Purpose", "Policy", "Responsibilities", "Review"])
        self.assertEqual(ids(check(src)), ["PC011"])
        self.assertEqual(ids(check(text())), [])

    def test_pc012(self):
        self.assertEqual(ids(check(text(bodies={"Review": ""}))), ["PC012"])
        self.assertEqual(ids(check(text())), [])

    def test_pc020(self):
        self.assertEqual(ids(check(text(board_resolution=""))), ["PC020"])
        self.assertNotIn("PC020", ids(check(text(status="draft", board_resolution=""))))

    def test_pc030_and_pc031(self):
        old = check(text(adopted_date="2025-03-02"))  # due 2026-03-02, 91 days ago
        self.assertEqual(ids(old), ["PC030"])
        self.assertIn("Mar 02, 2026, 91 days ago", old[0].message)
        soon = check(text(adopted_date="2025-06-21"))  # due in 20 days
        self.assertEqual(ids(soon), ["PC031"])
        # only adopted policies get a review check
        self.assertEqual(ids(check(text(status="retired", adopted_date="2020-01-01"))), [])

    def test_pc021(self):
        found = check(text(), reg(row(adopted_date="2026-01-13")))
        self.assertIn("PC021", ids(found))
        self.assertNotIn("PC021", ids(check(text(), reg(row()))))


if __name__ == "__main__":
    unittest.main()
