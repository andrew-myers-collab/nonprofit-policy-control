"""Command line: lint, register, review-due, coverage, sample-data, demo."""
import argparse
import json
import os
import sys
import tempfile
from datetime import date

from . import coverage, register, rules, sample
from .findings import InputError, counts, sort_key
from .parse import read_policy


def _date(text):
    from .dates import parse_date
    d = parse_date(text)
    if d is None:
        raise argparse.ArgumentTypeError(f"'{text}' is not a date in YYYY-MM-DD form")
    return d


def _window(text):
    if not text.isdigit():
        raise argparse.ArgumentTypeError("the window must be a whole number of days")
    return int(text)


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--today", type=_date, default=argparse.SUPPRESS, help="treat this date as today")
    common.add_argument("--format", choices=["text", "json", "md"], default=argparse.SUPPRESS)
    common.add_argument("--verbose", action="store_true", default=argparse.SUPPRESS, help="also show INFO notes")
    p = argparse.ArgumentParser(prog="policyctl", parents=[common],
                                description="Keep a policy register and check policy files.")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("lint", parents=[common], help="check policy files")
    s.add_argument("paths", nargs="+", metavar="PATH")
    s.add_argument("--register", required=True, metavar="FILE")
    s.add_argument("--grants", metavar="FILE")
    s.add_argument("--profile", metavar="FILE")
    s.add_argument("--window", type=_window, default=60, metavar="DAYS")

    s = sub.add_parser("register", parents=[common], help="make a register from policy files")
    s.add_argument("directory", metavar="DIR")
    s.add_argument("--out", required=True, metavar="FILE")

    s = sub.add_parser("review-due", parents=[common], help="list policies due for review")
    s.add_argument("--register", required=True, metavar="FILE")
    s.add_argument("--window", type=_window, default=60, metavar="DAYS")

    s = sub.add_parser("coverage", parents=[common], help="check the register against the grants")
    s.add_argument("--register", required=True, metavar="FILE")
    s.add_argument("--grants", required=True, metavar="FILE")

    s = sub.add_parser("sample-data", parents=[common], help="write synthetic sample data")
    s.add_argument("--out", required=True, metavar="DIR")

    sub.add_parser("demo", parents=[common], help="run the sample data and print a summary")
    return p


# ---- output helpers ----

def _visible(findings, verbose, fmt):
    return [f for f in findings if f.severity != "INFO" or verbose or fmt == "md"]


def _jf(f):
    return {"path": f.path, "loc": f.line, "id": f.id, "severity": f.severity, "message": f.message}


def _text_line(f):
    return f"{f.path}:{f.line if f.line else '-'}: {f.id} {f.severity} {f.message}"


def _md_cell(s):
    return str(s).replace("|", "\\|")


def _md_findings(findings):
    if not findings:
        return ["No findings.", ""]
    rows = ["| ID | Severity | Where | Message |", "| --- | --- | --- | --- |"]
    for f in findings:
        rows.append(f"| {f.id} | {f.severity} | {_md_cell(f.path)}:{f.line or '-'} | {_md_cell(f.message)} |")
    return rows + [""]


def _review_lines(items, window):
    lines = [f"Review due (window {window} days)"]
    for i in items:
        n = i["days_left"]
        lines.append(f"  {i['status']:<8}  {i['policy_id']}  v{i['version']}  due {i['due']}  "
                     f"{n} {'day' if abs(n) == 1 else 'days'}  {i['owner']}")
    if not items:
        lines.append("  Nothing is due.")
    return lines


def _summary(findings):
    c = counts(findings)
    return f"{c['ERROR']} ERROR, {c['WARN']} WARN"


# ---- commands ----

def run_lint(paths, register_path, grants_path, profile_path, today, window):
    profile = rules.load_profile(profile_path)
    reg = register.load(register_path)
    grants = coverage.load_grants(grants_path) if grants_path else None
    files = register.collect(paths)
    findings = register.check(reg)
    for real, shown in files:
        findings += rules.check_file(read_policy(real, shown), profile, today, window, reg)
    cov_rows = []
    if grants is not None:
        extra, cov_rows = coverage.check(reg, grants, grants_path, today)
        findings += extra
    findings.sort(key=sort_key)
    return len(files), findings, cov_rows, reg


def cmd_lint(a, today, fmt):
    n, findings, _, _ = run_lint(a.paths, a.register, a.grants, a.profile, today, a.window)
    shown = _visible(findings, a.verbose, fmt)
    if fmt == "json":
        out = json.dumps({"files": n, "findings": [_jf(f) for f in shown], "summary": counts(findings)}, indent=2)
    elif fmt == "md":
        out = "\n".join(["# Policy lint report", "", f"Linted {n} files: {_summary(findings)}", ""]
                        + _md_findings(shown)).rstrip()
    else:
        out = "\n".join([_text_line(f) for f in shown] + [f"Linted {n} files: {_summary(findings)}"])
    return out, 1 if counts(findings)["ERROR"] else 0


def cmd_register(a, today, fmt):
    rows, skipped = register.build(a.directory, a.out)
    register.write(rows, a.out)
    for s in skipped:
        print(f"Skipped {s}: it has no front matter.", file=sys.stderr)
    if fmt == "json":
        return json.dumps({"rows": len(rows), "skipped": skipped, "out": a.out}, indent=2), 0
    return f"Wrote {len(rows)} policies to {a.out}. Skipped {len(skipped)} files.", 0


def cmd_review_due(a, today, fmt):
    reg = register.load(a.register)
    items = register.review_items(reg, today, a.window)
    overdue = sum(i["status"] == "OVERDUE" for i in items)
    if fmt == "json":
        out = json.dumps({"window": a.window, "items": items,
                          "summary": {"OVERDUE": overdue, "DUE SOON": len(items) - overdue}}, indent=2)
    elif fmt == "md":
        lines = [f"# Review due (window {a.window} days)", ""]
        if items:
            lines += ["| Status | Policy | Version | Due | Days | Owner |", "| --- | --- | --- | --- | --- | --- |"]
            lines += [f"| {i['status']} | {i['policy_id']} | {i['version']} | {i['due']} | {i['days_left']} | "
                      f"{_md_cell(i['owner'])} |" for i in items]
        else:
            lines.append("Nothing is due.")
        out = "\n".join(lines)
    else:
        out = "\n".join(_review_lines(items, a.window))
    return out, 1 if overdue else 0


def cmd_coverage(a, today, fmt):
    reg = register.load(a.register)
    grants = coverage.load_grants(a.grants)
    findings, rows = coverage.check(reg, grants, a.grants, today)
    findings.sort(key=sort_key)
    shown = _visible(findings, a.verbose, fmt)
    if fmt == "json":
        out = json.dumps({"grants": [{k: r[k] for k in ("grant_id", "funder", "topic", "ok", "text")} for r in rows],
                          "findings": [_jf(f) for f in shown], "summary": counts(findings)}, indent=2)
    elif fmt == "md":
        lines = ["# Grant coverage", "", coverage.summary_line(rows), "",
                 "| Grant | Topic | Result |", "| --- | --- | --- |"]
        lines += [f"| {r['grant_id']} | {_md_cell(r['topic'])} | {_md_cell(r['text'])} |" for r in rows]
        out = "\n".join(lines + [""] + _md_findings(shown)).rstrip()
    else:
        out = "\n".join(coverage.table_lines(rows) + [coverage.summary_line(rows)]
                        + [_text_line(f) for f in shown])
    return out, 1 if counts(findings)["ERROR"] else 0


def cmd_sample(a, today, fmt):
    sample.write_sample(a.out)
    return (f"Wrote 8 policies, register.csv, grants.csv, and profile.json to {a.out}.\n"
            f"Use --today {sample.SAMPLE_TODAY} to get the planted findings."), 0


def cmd_demo(a, today, fmt):
    today = _date(sample.SAMPLE_TODAY)
    with tempfile.TemporaryDirectory() as tmp:
        sample.write_sample(tmp)
        j = lambda n: os.path.join(tmp, n)
        n, findings, cov_rows, reg = run_lint([j("policies")], j("register.csv"), j("grants.csv"),
                                              j("profile.json"), today, 60)
        items = register.review_items(reg, today, 60)
    lines = [f"Linted {n} files: {_summary(findings)}"]
    lines += [f"{f.id} {f.severity} {f.message}" for f in findings if f.id.startswith("GR") and f.severity != "INFO"]
    lines += coverage.table_lines(cov_rows) + [coverage.summary_line(cov_rows)]
    lines += _review_lines(items, 60)
    return "\n".join(lines), 0


COMMANDS = {"lint": cmd_lint, "register": cmd_register, "review-due": cmd_review_due,
            "coverage": cmd_coverage, "sample-data": cmd_sample, "demo": cmd_demo}


def main(argv=None):
    try:
        sys.stdout.reconfigure(errors="replace")
        sys.stderr.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    a = build_parser().parse_args(argv)
    today = getattr(a, "today", None) or date.today()
    fmt = getattr(a, "format", "text")
    a.verbose = getattr(a, "verbose", False)
    try:
        out, code = COMMANDS[a.command](a, today, fmt)
    except InputError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    print(out)
    return code
