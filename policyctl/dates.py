"""Month math and date text."""
import calendar
import re
from datetime import date

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def add_months(d, n):
    """Add n months. Clamp the day to the end of the target month."""
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    m += 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def parse_date(text):
    """Return a date for YYYY-MM-DD, else None."""
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text or "")
    if not m:
        return None
    try:
        return date(*map(int, m.groups()))
    except ValueError:
        return None


def fmt_date(d):
    return f"{MONTHS[d.month - 1]} {d.day:02d}, {d.year}"


def days_left(due, today):
    return (due - today).days
