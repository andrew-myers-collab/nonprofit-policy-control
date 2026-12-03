"""Check the register against the policies a grants file lists."""
import csv
from collections import namedtuple

from .dates import add_months, fmt_date, parse_date
from .findings import Finding, InputError
from .parse import read_policy
from .register import cycle_months, norm_topic

Grant = namedtuple("Grant", "line grant_id funder topic max_months board")
GRANT_COLUMNS = ["grant_id", "funder", "required_topic", "max_review_months", "board_adoption_required"]


def load_grants(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = [c for c in GRANT_COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise InputError(f"The grants file {path} lacks these columns: {', '.join(missing)}.")
            grants = []
            for rec in reader:
                v = {c: (rec.get(c) or "").strip() for c in GRANT_COLUMNS}
                where = f"The grants file {path}, line {reader.line_num}"
                if not v["grant_id"] or not v["required_topic"]:
                    raise InputError(f"{where}: grant_id and required_topic must not be empty.")
                if not v["max_review_months"].isdigit() or int(v["max_review_months"]) < 1:
                    raise InputError(f"{where}: max_review_months must be a whole number of 1 or more.")
                board = v["board_adoption_required"].lower()
                if board not in ("yes", "no"):
                    raise InputError(f"{where}: board_adoption_required must be yes or no.")
                grants.append(Grant(reader.line_num, v["grant_id"], v["funder"], v["required_topic"],
                                    int(v["max_review_months"]), board == "yes"))
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise InputError(f"Cannot read the grants file {path}: {e}")
    return grants


def file_resolution(reg, row):
    """Read board_resolution from the policy file. Empty if the file is missing."""
    try:
        pol = read_policy(reg.resolve(row.path), row.path)
    except InputError:
        return ""
    return (pol.fm or {}).get("board_resolution", "")


def check(reg, grants, grants_path, today, resolution_of=file_resolution):
    """Return (findings, one coverage row per grant line)."""
    out, rows = [], []
    for g in grants:
        def add(i, sev, msg):
            out.append(Finding(grants_path, g.line, i, sev, msg))

        key = norm_topic(g.topic)
        cands = [r for r in reg.rows if r.status == "adopted" and norm_topic(r.topic) == key]
        row = {"grant_id": g.grant_id, "funder": g.funder, "topic": g.topic, "ids": []}
        if not cands:
            add("GR001", "ERROR", f"Grant {g.grant_id} needs a {g.topic} policy. None is adopted.")
            row.update(ok=False, text="GAP  none adopted", ids=["GR001"])
            rows.append(row)
            continue
        newest = max(cands, key=lambda r: parse_date(r.adopted_date))
        adopted = parse_date(newest.adopted_date)
        errs = []
        if add_months(adopted, g.max_months) < today:
            add("GR002", "ERROR", f"Grant {g.grant_id} needs {g.topic} reviewed within {g.max_months} months. "
                f"{newest.policy_id} was last adopted on {fmt_date(adopted)}.")
            errs.append("GR002")
        if g.board and not resolution_of(reg, newest):
            add("GR003", "ERROR", f"Grant {g.grant_id} needs board adoption. "
                f"{newest.policy_id} has no board resolution.")
            errs.append("GR003")
        if len(cands) > 1:
            add("GR004", "WARN", f"{len(cands)} adopted policies cover {g.topic}: "
                f"{', '.join(r.policy_id for r in cands)}. Keep one.")
        base = f"{newest.policy_id} v{newest.version} adopted {fmt_date(adopted)}"
        if errs:
            row.update(ok=False, text=f"GAP  {base}: {' '.join(errs)}", ids=errs)
        else:
            nxt = fmt_date(add_months(adopted, cycle_months(newest.review_cycle_months)))
            row.update(ok=True, text=f"OK  {base}, next review {nxt}")
        rows.append(row)
    required = {norm_topic(g.topic) for g in grants}
    seen = set()
    for r in reg.rows:
        k = norm_topic(r.topic)
        if k not in required and k not in seen:
            seen.add(k)
            out.append(Finding(reg.path, r.line, "GR005", "INFO",
                               f"No grant requires the topic '{r.topic}' ({r.policy_id})."))
    return out, rows


def table_lines(rows):
    return [f"{r['grant_id']}  {r['topic']}  {r['text']}" for r in rows]


def summary_line(rows):
    ok = sum(r["ok"] for r in rows)
    return f"Coverage: {len(rows)} required topics, {ok} covered, {len(rows) - ok} not covered"
