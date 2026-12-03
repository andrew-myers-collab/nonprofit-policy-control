"""File checks: front matter, sections, review dates, board adoption, references, register match."""
import json
import re
from collections import namedtuple

from .dates import add_months, days_left, fmt_date, parse_date
from .findings import Finding, InputError, days_text
from .parse import norm_title
from .register import STATUSES, cycle_months

REQUIRED = ["policy_id", "title", "topic", "version", "adopted_date",
            "board_resolution", "review_cycle_months", "owner", "status"]

DEFAULT_PROFILE = {
    "required_sections": ["Purpose", "Scope", "Policy", "Responsibilities", "Procedure?", "Review"],
    "version_pattern": r"^\d+(\.\d+)?$",
    "reference_pattern": r"\b(POL-\d{3})\b",
}

# sections: list of (name, optional, key)
Profile = namedtuple("Profile", "sections version_re ref_re")


def make_profile(data):
    names = data["required_sections"]
    if not isinstance(names, list) or not all(isinstance(n, str) and n.strip("? ") for n in names):
        raise InputError("The profile field required_sections must be a list of section names.")
    sections = []
    for n in names:
        n = n.strip()
        opt = n.endswith("?")
        name = n.rstrip("?").strip()
        sections.append((name, opt, norm_title(name)))
    try:
        return Profile(sections, re.compile(data["version_pattern"]), re.compile(data["reference_pattern"]))
    except (re.error, TypeError) as e:
        raise InputError(f"The profile has a bad pattern: {e}")


def load_profile(path=None):
    data = dict(DEFAULT_PROFILE)
    if path:
        try:
            with open(path, encoding="utf-8-sig") as f:
                user = json.load(f)
        except (OSError, ValueError) as e:
            raise InputError(f"Cannot read the profile {path}: {e}")
        if not isinstance(user, dict):
            raise InputError(f"The profile {path} must be a JSON object.")
        data.update(user)
    return make_profile(data)


def check_file(p, profile, today, window, register=None):
    """Return the findings for one parsed policy file."""
    out = []

    def add(line, fid, sev, msg):
        out.append(Finding(p.path, line, fid, sev, msg))

    if p.fm is None:
        add(1, "PC001", "ERROR", "This file has no front matter. Add a block between two --- lines at the top.")
        return out
    fm = p.fm

    def at(key):
        return p.fm_line.get(key, p.fm_start)

    status = fm.get("status", "")

    # Front matter fields
    for k in REQUIRED:
        if fm.get(k, "") == "":
            if k == "board_resolution" and status in ("draft", "adopted"):
                continue  # drafts may have none; adopted is reported as PC020
            add(at(k), "PC002", "ERROR", f"The field '{k}' is empty or missing.")
    ver = fm.get("version", "")
    if ver and not profile.version_re.search(ver):
        add(at("version"), "PC003", "ERROR", f"The version '{ver}' does not match the pattern "
            f"{profile.version_re.pattern}.")
    adopted_text = fm.get("adopted_date", "")
    adopted = parse_date(adopted_text)
    if adopted_text and adopted is None:
        add(at("adopted_date"), "PC004", "ERROR", f"The adopted_date '{adopted_text}' is not a date in YYYY-MM-DD form.")
    cycle_text = fm.get("review_cycle_months", "")
    cycle = cycle_months(cycle_text)
    if cycle_text and cycle is None:
        add(at("review_cycle_months"), "PC004", "ERROR",
            f"The review_cycle_months '{cycle_text}' must be a whole number from 1 to 60.")
    if status and status not in STATUSES:
        add(at("status"), "PC004", "ERROR", f"The status '{status}' must be draft, adopted, or retired.")
    if adopted and adopted > today:
        add(at("adopted_date"), "PC005", "WARN", f"The adopted_date {adopted_text} is after today ({today.isoformat()}).")

    # Sections
    by_key = {}
    for s in p.sections:
        by_key.setdefault(s.key, s)
    names = [n for n, _, _ in profile.sections]
    found = []
    for idx, (name, optional, key) in enumerate(profile.sections):
        s = by_key.get(key)
        if s is None:
            if not optional:
                add(None, "PC010", "ERROR", f"The required section '{name}' is missing.")
            continue
        found.append((s.line, idx, name))
        if not s.has_text:
            add(s.line, "PC012", "WARN", f"The section '{name}' has no text.")
    top = -1
    for line, idx, name in sorted(found):
        if idx < top:
            add(line, "PC011", "WARN", f"The section '{name}' is out of order. Expected order: {', '.join(names)}.")
            break
        top = idx

    # Board adoption and review date
    if status == "adopted":
        if fm.get("board_resolution", "") == "":
            add(at("board_resolution"), "PC020", "ERROR",
                "This policy is adopted but has no board resolution. Name the minutes item.")
        if adopted and cycle:
            due = add_months(adopted, cycle)
            left = days_left(due, today)
            if left < 0:
                add(at("adopted_date"), "PC030", "ERROR",
                    f"The review was due on {fmt_date(due)}, {days_text(-left)} ago.")
            elif left <= window:
                add(at("adopted_date"), "PC031", "WARN",
                    f"The review is due on {fmt_date(due)}, in {days_text(left)}.")

    if register is not None:
        out += _register_checks(p, fm, status, profile, register)
    return out


def _register_checks(p, fm, status, profile, reg):
    out = []
    own = fm.get("policy_id", "")
    row = reg.by_path(p.path) or (reg.by_id(own) if own else None)
    if row is None:
        out.append(Finding(p.path, None, "PC052", "WARN", "This file is not in the register."))
    else:
        for field in ("version", "status", "adopted_date"):
            mine = fm.get(field, "")
            theirs = getattr(row, field)
            if mine and mine != theirs:
                line = p.fm_line.get(field, p.fm_start)
                out.append(Finding(p.path, line, "PC053", "ERROR",
                                   f"The register says {field} is '{theirs}'. This file says '{mine}'."))
                if field == "adopted_date":
                    out.append(Finding(p.path, line, "PC021", "WARN",
                                       "The adoption date differs from the register. "
                                       "Check the board minutes and fix one of them."))
    seen = set()
    for no, text in p.body:
        for m in profile.ref_re.finditer(text):
            rid = m.group(1) if m.re.groups else m.group(0)
            if rid == own or rid in seen:
                continue
            seen.add(rid)
            ref = reg.by_id(rid)
            if ref is None:
                out.append(Finding(p.path, no, "PC040", "ERROR", f"{rid} is not in the register."))
            elif ref.status == "retired":
                out.append(Finding(p.path, no, "PC041", "ERROR", f"{rid} is retired. Remove the reference."))
            elif ref.status == "draft" and status == "adopted":
                out.append(Finding(p.path, no, "PC042", "WARN",
                                   f"{rid} is still a draft. An adopted policy should not depend on it."))
    return out
