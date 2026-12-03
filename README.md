# nonprofit-policy-control

[![ci](https://github.com/andrew-myers-collab/nonprofit-policy-control/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/nonprofit-policy-control/actions/workflows/ci.yml)

A small nonprofit often has to show a grant funder that it holds certain policies, that the board adopted them, and that they were reviewed on time. The policies sit in folders and no list ties them together. `policyctl` keeps a policy register, checks the policy files against it, and checks the register against a list of policy topics that you copy from your grant terms.

This tool checks files and lists you give it. It does not say what a funder or a law requires, and it does not make a policy program compliant.

## Quick start

Needs Python 3.12 or newer. There are no other dependencies.

```
python -m policyctl demo
python -m policyctl sample-data --out sample
python -m policyctl --today 2026-06-01 lint sample/policies --register sample/register.csv --grants sample/grants.csv
```

Your own files:

```
python -m policyctl register policies --out register.csv
python -m policyctl lint policies --register register.csv --grants grants.csv
python -m policyctl review-due --register register.csv
python -m policyctl coverage --register register.csv --grants grants.csv
```

Global options go before or after the command: `--today YYYY-MM-DD`, `--format text|json|md`, `--verbose` (show INFO notes). Exit codes: 0 no ERROR; 1 one or more ERROR (`review-due`: one or more OVERDUE); 2 usage error, unreadable file, or bad register, grants file, or profile.

## Sample output

`python -m policyctl demo` (fixed date 2026-06-01):

```
Linted 8 files: 15 ERROR, 8 WARN
GR002 ERROR Grant G-101 needs financial controls reviewed within 12 months. POL-004 was last adopted on Jan 15, 2024.
GR003 ERROR Grant G-101 needs board adoption. POL-004 has no board resolution.
GR004 WARN 2 adopted policies cover data privacy: POL-006, POL-009. Keep one.
GR001 ERROR Grant G-102 needs a gift acceptance policy. None is adopted.
G-100  conflict of interest  OK  POL-001 v2 adopted Jan 12, 2026, next review Jan 12, 2027
G-100  whistleblower  OK  POL-002 v1.0 adopted Sep 10, 2025, next review Sep 10, 2027
G-100  records retention  OK  POL-003 v1.0.1 adopted Jun 21, 2025, next review Jun 21, 2026
G-101  financial controls  GAP  POL-004 v1 adopted Jan 15, 2024: GR002 GR003
G-101  data privacy  OK  POL-006 v1.1 adopted Nov 21, 2025, next review Nov 21, 2026
G-101  expense reimbursement  OK  POL-011 v1.0 adopted Aug 01, 2025, next review Aug 01, 2027
G-102  gift acceptance  GAP  none adopted
Coverage: 7 required topics, 5 covered, 2 not covered
Review due (window 60 days)
  OVERDUE   POL-004  v1  due 2025-01-15  -502 days  Treasurer
  DUE SOON  POL-003  v1.0.1  due 2026-06-21  20 days  Executive Director
```

One line of `lint` output:

```
sample/policies/financial-controls.md:6: PC030 ERROR The review was due on Jan 15, 2025, 502 days ago.
```

## Front matter

Each policy is a Markdown file that starts with a block between two `---` lines. Each line is `key: value`.

| Field | Meaning |
| --- | --- |
| `policy_id` | Your own id, for example `POL-001` |
| `title` | Policy title |
| `topic` | Topic name, for example `conflict of interest` |
| `version` | Must match the profile pattern (default: `2` or `2.1`) |
| `adopted_date` | Date the board adopted this version, `YYYY-MM-DD` |
| `board_resolution` | Where the vote is recorded, for example `2026-03 minutes item 4`. May be empty only for drafts |
| `review_cycle_months` | 1 to 60 |
| `owner` | A role, not a person |
| `status` | `draft`, `adopted`, or `retired` |

## Register and grants files

Register columns: `policy_id,title,topic,version,adopted_date,review_cycle_months,owner,status,path`. The `path` is relative to the folder that holds the register. `policyctl register` writes this file from your policy files and skips files that have no front matter.

Grants file columns: `grant_id,funder,required_topic,max_review_months,board_adoption_required`. Use one row for each topic a grant needs. You write this list from your grant terms. The tool does not know what a funder requires. (2 CFR Part 200, the Uniform Guidance, is one source of funder conditions. IRS Form 990 Part VI asks about written policies such as conflict of interest, whistleblower, and document retention; see the current Form 990 instructions. This is only why these topics are common. The tool contains no legal rule.)

```
grant_id,funder,required_topic,max_review_months,board_adoption_required
G-100,Demo Community Fund,conflict of interest,12,yes
```

Topic names compare in lower case with spaces collapsed.

An optional profile (`--profile FILE`, JSON) changes the required sections and patterns. A `?` after a section name marks it optional. Built-in default:

```
{"required_sections": ["Purpose", "Scope", "Policy", "Responsibilities", "Procedure?", "Review"],
 "version_pattern": "^\\d+(\\.\\d+)?$",
 "reference_pattern": "\\b(POL-\\d{3})\\b"}
```

## Checks

| ID | Severity | Meaning |
| --- | --- | --- |
| PC001 | ERROR | No front matter |
| PC002 | ERROR | A required field is empty or missing (`board_resolution` may be empty for drafts; adopted policies get PC020 instead) |
| PC003 | ERROR | Version does not match the pattern |
| PC004 | ERROR | A date, number, or status is invalid |
| PC005 | WARN | `adopted_date` is after today |
| PC010 | ERROR | A required section is missing |
| PC011 | WARN | Sections are out of order |
| PC012 | WARN | A section has no text |
| PC020 | ERROR | Adopted policy with no board resolution |
| PC021 | WARN | `adopted_date` differs from the register |
| PC030 | ERROR | Review is overdue (adopted policies only) |
| PC031 | WARN | Review is due within the window (default 60 days) |
| PC040 | ERROR | The file names a policy id that is not in the register |
| PC041 | ERROR | The file names a retired policy |
| PC042 | WARN | An adopted policy names a draft |
| PC050 | ERROR | Duplicate `policy_id` in the register |
| PC051 | ERROR | A register path does not exist |
| PC052 | WARN | A linted file is not in the register |
| PC053 | ERROR | Register version, status, or `adopted_date` differs from the file (one finding per field) |
| GR001 | ERROR | No adopted policy for a required topic |
| GR002 | ERROR | The newest adopted policy is older than `max_review_months` |
| GR003 | ERROR | Board adoption required, but the policy has no board resolution |
| GR004 | WARN | More than one adopted policy covers the topic |
| GR005 | INFO | A topic in the register is required by no grant (shown with `--verbose` or `--format md`) |

A date difference between a file and the register gives both PC053 and PC021. The board resolution for GR003 is read from the policy file at the register path; a missing file counts as no resolution.

## Review-due math

`review_due = adopted_date + review_cycle_months`. If the target month is shorter, the day moves to the last day of that month (Jan 31 plus 1 month is Feb 28, or Feb 29 in a leap year). `days_left = review_due - today`. Below 0 is OVERDUE (PC030). From 0 up to the window is DUE SOON (PC031). The GR002 test is `adopted_date + max_review_months < today`.

## Design notes

- Python standard library only. The front matter is parsed by hand: a line is `key: value`.
- Same design idea as the sibling `doc-control-linter` project: a register, a front matter parser, month math, and one finding format: `<path>:<line or ->: <ID> <SEVERITY> <message>`.
- Findings sort by path, line, then id. Messages use plain words for non-engineers.
- The tool only reads. It never changes a policy file, the register, or the grants file (a test checks file hashes).
- Output as text, JSON (`{"files", "findings", "summary"}`), or Markdown.

## Limits

- Markdown files only. No .docx or PDF, no approval workflow, no signatures.
- Sections are found by heading text, with leading numbers ignored. A heading inside a code fence is ignored.
- Policy references are found with a regular expression. Only the first mention of each id is reported.
- The board resolution is a free text reference. The tool does not check that the minutes exist.
- The tool does not decide which policies a funder needs. You list them.

## Tests

```
python -m unittest discover -s tests -v
```

All data is synthetic. "Demo Neighborhood Aid", its funders, and its policies are made up.

## License

MIT. See `LICENSE`.
