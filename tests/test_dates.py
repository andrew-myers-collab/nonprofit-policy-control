import unittest
from datetime import date

from helpers import TODAY, check, ids, text
from policyctl.dates import add_months, days_left, fmt_date


class DateTests(unittest.TestCase):
    def test_clamp_to_month_end(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2026, 8, 31), 1), date(2026, 9, 30))
        self.assertEqual(add_months(date(2025, 11, 15), 3), date(2026, 2, 15))

    def test_leap_year(self):
        self.assertEqual(add_months(date(2024, 2, 29), 12), date(2025, 2, 28))
        self.assertEqual(add_months(date(2024, 1, 31), 1), date(2024, 2, 29))
        self.assertEqual(fmt_date(date(2026, 3, 2)), "Mar 02, 2026")

    def test_days_left_sign(self):
        self.assertEqual(days_left(date(2026, 6, 11), TODAY), 10)
        self.assertEqual(days_left(date(2026, 5, 22), TODAY), -10)
        self.assertEqual(days_left(TODAY, TODAY), 0)

    def test_window_edges(self):
        # adopted 2025-08-01 + 12 months = 2026-08-01 = 61 days after today
        src = text(adopted_date="2025-08-01")
        self.assertNotIn("PC031", ids(check(src, window=60)))
        self.assertIn("PC031", ids(check(src, window=61)))
        # due today is a warning, not an error
        due_today = text(adopted_date="2025-06-01")
        self.assertIn("PC031", ids(check(due_today)))
        self.assertNotIn("PC030", ids(check(due_today)))


if __name__ == "__main__":
    unittest.main()
