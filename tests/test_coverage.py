import unittest

from helpers import TODAY, reg, row
from policyctl import coverage
from policyctl.coverage import Grant


def run(rows, grants, resolution="2026-01 minutes"):
    return coverage.check(reg(*rows), grants, "grants.csv", TODAY, lambda r, w: resolution)


def grant(topic="demo topic", months=12, board=False, gid="G-1"):
    return Grant(2, gid, "Demo Fund", topic, months, board)


def ids(found):
    return [f.id for f in found]


class CoverageTests(unittest.TestCase):
    def test_gr001(self):
        found, rows = run([row(status="draft")], [grant()])
        self.assertEqual(ids(found), ["GR001"])
        self.assertEqual(found[0].message, "Grant G-1 needs a demo topic policy. None is adopted.")
        self.assertFalse(rows[0]["ok"])

    def test_gr002(self):
        found, _ = run([row(adopted_date="2025-01-01")], [grant(months=12)])
        self.assertEqual(ids(found), ["GR002"])
        found, _ = run([row(adopted_date="2025-06-01")], [grant(months=12)])  # exactly 12 months: fine
        self.assertEqual(ids(found), [])

    def test_gr003(self):
        found, _ = run([row()], [grant(board=True)], resolution="")
        self.assertEqual(ids(found), ["GR003"])
        self.assertEqual(ids(run([row()], [grant(board=True)])[0]), [])
        self.assertEqual(ids(run([row()], [grant(board=False)], resolution="")[0]), [])

    def test_gr004(self):
        found, rows = run([row(), row(line=3, policy_id="POL-002", adopted_date="2025-12-01")], [grant()])
        self.assertEqual(ids(found), ["GR004"])
        self.assertTrue(rows[0]["ok"])  # a warning does not make a gap
        self.assertIn("POL-001 v1.0 adopted Jan 12, 2026, next review Jan 12, 2027", rows[0]["text"])

    def test_gr005(self):
        found, _ = run([row(), row(line=3, policy_id="POL-002", topic="other")], [grant()])
        self.assertEqual(ids(found), ["GR005"])
        self.assertEqual(found[0].severity, "INFO")

    def test_topic_compare_ignores_case_and_spacing(self):
        found, rows = run([row(topic="Demo   TOPIC")], [grant(topic="demo topic")])
        self.assertEqual(ids(found), [])
        self.assertTrue(rows[0]["ok"])


if __name__ == "__main__":
    unittest.main()
