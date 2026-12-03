"""Small builders shared by the tests."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from policyctl import rules  # noqa: E402
from policyctl.parse import parse_text  # noqa: E402
from policyctl.register import Register, Row  # noqa: E402

TODAY = date(2026, 6, 1)
PROFILE = rules.load_profile()
SECTIONS = ["Purpose", "Scope", "Policy", "Responsibilities", "Review"]

FM = {"policy_id": "POL-001", "title": "Demo Policy", "topic": "demo topic", "version": "1.0",
      "adopted_date": "2026-01-12", "board_resolution": "2026-01 minutes item 3",
      "review_cycle_months": "12", "owner": "Board Secretary", "status": "adopted"}


def text(fm=None, sections=SECTIONS, bodies=None, **over):
    """Return policy file text. Pass fm=False for no front matter."""
    data = dict(FM)
    data.update(over)
    lines = []
    if fm is not False:
        lines = ["---"] + [f"{k}: {v}" for k, v in data.items()] + ["---"]
    lines += ["# Demo Policy", ""]
    for i, s in enumerate(sections, 1):
        body = (bodies or {}).get(s, "Some words.")
        lines += [f"## {i}. {s}", "", body, ""]
    return "\n".join(lines)


def check(src, register=None, window=60, today=TODAY, profile=PROFILE):
    return rules.check_file(parse_text("f.md", src), profile, today, window, register)


def ids(findings):
    return [f.id for f in findings]


def row(line=2, **over):
    v = {"policy_id": "POL-001", "title": "Demo Policy", "topic": "demo topic", "version": "1.0",
         "adopted_date": "2026-01-12", "review_cycle_months": "12", "owner": "Board Secretary",
         "status": "adopted", "path": "f.md"}
    v.update(over)
    return Row(**v, line=line)


def reg(*rows):
    return Register("reg.csv", list(rows))


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
