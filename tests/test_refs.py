import unittest

from helpers import check, ids, reg, row, text


def body(s):
    return text(bodies={"Policy": s})


class RefTests(unittest.TestCase):
    def setUp(self):
        self.reg = reg(row(),
                       row(line=3, policy_id="POL-002", status="adopted", path="g.md"),
                       row(line=4, policy_id="POL-003", status="retired", path="h.md"),
                       row(line=5, policy_id="POL-004", status="draft", path="i.md"))

    def test_pc040(self):
        self.assertEqual(ids(check(body("See POL-099."), self.reg)), ["PC040"])

    def test_pc041(self):
        self.assertEqual(ids(check(body("See POL-003."), self.reg)), ["PC041"])

    def test_pc042(self):
        self.assertEqual(ids(check(body("See POL-004."), self.reg)), ["PC042"])
        draft_self = text(status="draft", bodies={"Policy": "See POL-004."})
        self.assertEqual(ids(check(draft_self, self.reg)), ["PC053"])  # only the status mismatch

    def test_own_id_and_good_refs_ignored(self):
        self.assertEqual(ids(check(body("This is POL-001. See POL-002."), self.reg)), [])


if __name__ == "__main__":
    unittest.main()
