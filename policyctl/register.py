"""The policy register: load, check, and build from policy files."""
import csv
import os
from collections import namedtuple

from .dates import add_months, days_left, parse_date
from .findings import Finding, InputError
from .parse import read_policy

COLUMNS = ["policy_id", "title", "topic", "version", "adopted_date",
           "review_cycle_months", "owner", "status", "path"]
STATUSES = ("draft", "adopted", "retired")
Row = namedtuple("Row", COLUMNS + ["line"])


def cycle_months(text):
    """Return the cycle as an int from 1 to 60, else None."""
    if text.isdigit() and 1 <= int(text) <= 60:
        return int(text)
    return None


def norm_topic(text):
    return " ".join(text.lower().split())


class Register:
    def __init__(self, path, rows):
        self.path = path
        self.rows = rows
        self.base = os.path.dirname(os.path.abspath(path))
        self._by_id = {}
        for r in rows:
            self._by_id.setdefault(r.policy_id, r)
        self._by_path = {}
        for r in rows:
            if r.path:
                self._by_path.setdefault(self.resolve(r.path), r)

    def resolve(self, rel):
        return os.path.normcase(os.path.abspath(os.path.join(self.base, rel)))

    def by_id(self, policy_id):
        return self._by_id.get(policy_id)

    def by_path(self, file_path):
        return self._by_path.get(os.path.normcase(os.path.abspath(file_path)))


def load(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
            if missing:
                raise InputError(f"The register {path} lacks these columns: {', '.join(missing)}.")
            rows = []
            for rec in reader:
                v = {c: (rec.get(c) or "").strip() for c in COLUMNS}
                where = f"The register {path}, line {reader.line_num}"
                if not v["policy_id"]:
                    raise InputError(f"{where}: policy_id is empty.")
                if v["status"] not in STATUSES:
                    raise InputError(f"{where}: status '{v['status']}' is not draft, adopted, or retired.")
                if v["adopted_date"] and parse_date(v["adopted_date"]) is None:
                    raise InputError(f"{where}: adopted_date '{v['adopted_date']}' is not YYYY-MM-DD.")
                if v["review_cycle_months"] and cycle_months(v["review_cycle_months"]) is None:
                    raise InputError(f"{where}: review_cycle_months must be a number from 1 to 60.")
                if v["status"] == "adopted" and not (v["adopted_date"] and v["review_cycle_months"]):
                    raise InputError(f"{where}: an adopted policy needs adopted_date and review_cycle_months.")
                rows.append(Row(**v, line=reader.line_num))
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise InputError(f"Cannot read the register {path}: {e}")
    return Register(path, rows)


def check(reg):
    """PC050 and PC051: problems inside the register itself."""
    out = []
    first = {}
    for r in reg.rows:
        if r.policy_id in first:
            out.append(Finding(reg.path, r.line, "PC050", "ERROR",
                               f"The policy_id {r.policy_id} appears twice in the register "
                               f"(lines {first[r.policy_id]} and {r.line})."))
        else:
            first[r.policy_id] = r.line
        if not r.path or not os.path.isfile(reg.resolve(r.path)):
            out.append(Finding(reg.path, r.line, "PC051", "ERROR",
                               f"The file '{r.path}' for {r.policy_id} does not exist."))
    return out


def review_items(reg, today, window):
    """Adopted policies that are overdue or due within the window, soonest first."""
    items = []
    for r in reg.rows:
        if r.status != "adopted":
            continue
        due = add_months(parse_date(r.adopted_date), cycle_months(r.review_cycle_months))
        left = days_left(due, today)
        if left < 0:
            status = "OVERDUE"
        elif left <= window:
            status = "DUE SOON"
        else:
            continue
        items.append({"policy_id": r.policy_id, "version": r.version, "due": due.isoformat(),
                      "days_left": left, "owner": r.owner, "status": status})
    items.sort(key=lambda i: (i["due"], i["policy_id"]))
    return items


def collect(paths):
    """Return (real path, shown path) for every .md file under the given paths."""
    out, seen = [], set()
    for p in paths:
        if os.path.isdir(p):
            found = []
            for root, dirs, files in os.walk(p):
                dirs.sort()
                found += [os.path.join(root, f) for f in sorted(files) if f.lower().endswith(".md")]
        elif os.path.isfile(p):
            found = [p]
        else:
            raise InputError(f"The path {p} does not exist.")
        for f in found:
            key = os.path.normcase(os.path.abspath(f))
            if key not in seen:
                seen.add(key)
                out.append((f, f.replace("\\", "/")))
    return out


def build(directory, out_path):
    """Make register rows from policy files. Return (rows as dicts, skipped paths)."""
    rows, skipped = [], []
    out_dir = os.path.dirname(os.path.abspath(out_path))
    for real, shown in collect([directory]):
        pol = read_policy(real, shown)
        if pol.fm is None:
            skipped.append(shown)
            continue
        row = {c: pol.fm.get(c, "") for c in COLUMNS if c != "path"}
        try:
            rel = os.path.relpath(os.path.abspath(real), out_dir)
        except ValueError:
            rel = os.path.abspath(real)
        row["path"] = rel.replace("\\", "/")
        rows.append(row)
    rows.sort(key=lambda r: (r["policy_id"], r["path"]))
    return rows, skipped


def write(rows, out_path):
    parent = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
