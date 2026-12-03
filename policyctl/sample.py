"""Write synthetic sample data for the fictional "Demo Neighborhood Aid"."""
import json
import os

from .register import COLUMNS, write
from .rules import DEFAULT_PROFILE

SAMPLE_TODAY = "2026-06-01"

_TEXT = {
    "Purpose": "This policy states why Demo Neighborhood Aid has this rule.",
    "Scope": "This policy applies to the board, staff, and volunteers.",
    "Policy": "Demo Neighborhood Aid follows the rule described in this section.",
    "Responsibilities": "The owner keeps this policy current. The board adopts each new version.",
    "Procedure": "Follow the steps that the owner lists for this policy.",
    "Review": "The board reviews this policy on the cycle in the front matter.",
}
_ORDER = ["Purpose", "Scope", "Policy", "Responsibilities", "Procedure", "Review"]


def _file(fm, title, sections=None, replace=None):
    """Build a policy file. sections lists headings in order; replace changes a section body."""
    lines = []
    if fm:
        lines.append("---")
        lines += [f"{k}: {v}" for k, v in fm.items()]
        lines.append("---")
    lines += [f"# {title}", ""]
    texts = dict(_TEXT)
    texts.update(replace or {})
    for i, name in enumerate(sections or _ORDER, 1):
        lines += [f"## {i}. {name}", "", texts[name], ""]
    return "\n".join(lines)


def _fm(pid, title, topic, ver, date, cycle, owner, status, res):
    return {"policy_id": pid, "title": title, "topic": topic, "version": ver, "adopted_date": date,
            "board_resolution": res, "review_cycle_months": cycle, "owner": owner, "status": status}


def policies():
    """Return {file name: text}. Each file plants the findings noted in the comment."""
    p = {}
    # clean
    p["conflict-of-interest.md"] = _file(
        _fm("POL-001", "Conflict of Interest Policy", "conflict of interest", "2", "2026-01-12", 12,
            "Board Secretary", "adopted", "2026-01 minutes item 3"),
        "Conflict of Interest Policy", replace={"Policy": "Board members disclose conflicts. See also POL-002."})
    # clean
    p["whistleblower.md"] = _file(
        _fm("POL-002", "Whistleblower Policy", "whistleblower", "1.0", "2025-09-10", 24,
            "Board Secretary", "adopted", "2025-09 minutes item 5"), "Whistleblower Policy")
    # PC003, PC010, PC031 (due in 20 days), PC040, PC041
    p["records-retention.md"] = _file(
        _fm("POL-003", "Records Retention Policy", "records retention", "1.0.1", "2025-06-21", 12,
            "Executive Director", "adopted", "2025-06 minutes item 2"),
        "Records Retention Policy", ["Purpose", "Scope", "Policy", "Procedure", "Review"],
        {"Policy": "Keep records as listed. See POL-099 for audits and POL-010 for petty cash."})
    # PC020, PC030 (adopted 2024-01-15, cycle 12)
    p["financial-controls.md"] = _file(
        _fm("POL-004", "Financial Controls Policy", "financial controls", "1", "2024-01-15", 12,
            "Treasurer", "adopted", ""), "Financial Controls Policy")
    # PC001
    p["volunteer-screening.md"] = _file(None, "Volunteer Screening Policy")
    # PC011, PC012, PC053 and PC021 (the register differs)
    p["data-privacy.md"] = _file(
        _fm("POL-006", "Data Privacy Policy", "data privacy", "1.0", "2025-11-20", 12,
            "Executive Director", "adopted", "2025-11 minutes item 4"),
        "Data Privacy Policy", ["Purpose", "Policy", "Scope", "Responsibilities", "Procedure", "Review"],
        {"Procedure": ""})
    # PC005 (adopted date is in the future); a draft needs no resolution
    p["gift-acceptance.md"] = _file(
        _fm("POL-007", "Gift Acceptance Policy", "gift acceptance", "0.1", "2026-09-01", 12,
            "Board Chair", "draft", ""), "Gift Acceptance Policy")
    # PC042 (refers to a draft), PC052 (not in the register)
    p["expense-reimbursement.md"] = _file(
        _fm("POL-008", "Expense Reimbursement Policy", "expense reimbursement", "1.0", "2025-10-05", 12,
            "Treasurer", "adopted", "2025-10 minutes item 1"),
        "Expense Reimbursement Policy", replace={"Policy": "Pay approved expenses. Gifts follow POL-007."})
    return p


def _row(pid, title, topic, ver, date, cycle, owner, status, path):
    return dict(zip(COLUMNS, [pid, title, topic, ver, date, cycle, owner, status, path]))


def register_rows():
    d = "policies/"
    return [
        _row("POL-001", "Conflict of Interest Policy", "conflict of interest", "2", "2026-01-12", 12,
             "Board Secretary", "adopted", d + "conflict-of-interest.md"),
        _row("POL-002", "Whistleblower Policy", "whistleblower", "1.0", "2025-09-10", 24,
             "Board Secretary", "adopted", d + "whistleblower.md"),
        _row("POL-003", "Records Retention Policy", "records retention", "1.0.1", "2025-06-21", 12,
             "Executive Director", "adopted", d + "records-retention.md"),
        _row("POL-004", "Financial Controls Policy", "financial controls", "1", "2024-01-15", 12,
             "Treasurer", "adopted", d + "financial-controls.md"),
        # version and adopted date differ from the file
        _row("POL-006", "Data Privacy Policy", "data privacy", "1.1", "2025-11-21", 12,
             "Executive Director", "adopted", d + "data-privacy.md"),
        _row("POL-007", "Gift Acceptance Policy", "gift acceptance", "0.1", "2026-09-01", 12,
             "Board Chair", "draft", d + "gift-acceptance.md"),
        # the next three rows name files that do not exist (PC051)
        _row("POL-009", "Data Privacy Policy (old)", "data privacy", "1.0", "2025-02-01", 24,
             "Executive Director", "adopted", d + "data-privacy-2025.md"),
        _row("POL-010", "Petty Cash Policy", "petty cash", "1.0", "2023-04-01", 12,
             "Treasurer", "retired", d + "petty-cash.md"),
        _row("POL-011", "Expense Reimbursement Policy", "expense reimbursement", "1.0", "2025-08-01", 24,
             "Treasurer", "adopted", d + "expense-reimbursement-2025.md"),
    ]


GRANTS = """grant_id,funder,required_topic,max_review_months,board_adoption_required
G-100,Demo Community Fund,conflict of interest,12,yes
G-100,Demo Community Fund,whistleblower,24,yes
G-100,Demo Community Fund,records retention,36,no
G-101,Example Family Foundation,financial controls,12,yes
G-101,Example Family Foundation,data privacy,24,no
G-101,Example Family Foundation,expense reimbursement,24,no
G-102,Sample County Program,gift acceptance,12,yes
"""


def write_sample(out_dir):
    pol_dir = os.path.join(out_dir, "policies")
    os.makedirs(pol_dir, exist_ok=True)
    for name, text in policies().items():
        with open(os.path.join(pol_dir, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    write(register_rows(), os.path.join(out_dir, "register.csv"))
    with open(os.path.join(out_dir, "grants.csv"), "w", encoding="utf-8", newline="\n") as f:
        f.write(GRANTS)
    with open(os.path.join(out_dir, "profile.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(DEFAULT_PROFILE, f, indent=2)
        f.write("\n")
