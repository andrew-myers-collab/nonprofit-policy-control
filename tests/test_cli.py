import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from policyctl import cli, sample  # noqa: E402

PLANTED = ["PC001", "PC003", "PC010", "PC011", "PC020", "PC030", "PC031", "PC040", "PC041",
           "PC051", "PC052", "PC053", "GR001", "GR002", "GR003", "GR004"]


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(args))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def hashes(root):
    out = {}
    for base, _, files in os.walk(root):
        for f in files:
            p = os.path.join(base, f)
            with open(p, "rb") as fh:
                out[p] = hashlib.sha256(fh.read()).hexdigest()
    return out


class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        sample.write_sample(cls.d)
        cls.reg = os.path.join(cls.d, "register.csv")
        cls.grants = os.path.join(cls.d, "grants.csv")
        cls.args = ["--today", "2026-06-01", "lint", os.path.join(cls.d, "policies"),
                    "--register", cls.reg, "--grants", cls.grants]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_exit_codes(self):
        self.assertEqual(run(*self.args)[0], 1)
        self.assertEqual(run("lint", "nowhere", "--register", "nope.csv")[0], 2)
        self.assertEqual(run("--today", "not-a-date", "demo")[0], 2)
        self.assertEqual(run("review-due", "--register", self.reg, "--today", "2026-06-01")[0], 1)
        # a register that lists only the clean files has no register errors
        with open(self.reg, encoding="utf-8") as f:
            keep = [ln for ln in f if ln.startswith(("policy_id", "POL-001", "POL-002"))]
        small = os.path.join(self.d, "small", "register.csv")
        os.makedirs(os.path.dirname(small))
        with open(small, "w", encoding="utf-8", newline="") as f:
            f.writelines(ln.replace("policies/", "../policies/") for ln in keep)
        clean = os.path.join(self.d, "policies", "conflict-of-interest.md")
        code, out, _ = run("--today", "2026-06-01", "lint", clean, "--register", small)
        self.assertEqual((code, out.strip()), (0, "Linted 1 files: 0 ERROR, 0 WARN"))

    def test_json(self):
        code, out, _ = run("--format", "json", *self.args)
        data = json.loads(out)
        self.assertEqual(data["files"], 8)
        self.assertEqual(set(data["summary"]), {"ERROR", "WARN"})
        self.assertEqual(set(data["findings"][0]), {"path", "loc", "id", "severity", "message"})
        self.assertNotIn("GR005", [f["id"] for f in data["findings"]])
        code, out, _ = run("--format", "json", "--verbose", *self.args)
        self.assertIn("GR005", [f["id"] for f in json.loads(out)["findings"]])

    def test_markdown(self):
        code, out, _ = run("--format", "md", *self.args)
        self.assertTrue(out.startswith("# Policy lint report"))
        self.assertIn("| ID | Severity | Where | Message |", out)
        self.assertIn("GR005", out)  # md shows INFO

    def test_sample_data_shows_every_planted_id(self):
        code, out, _ = run(*self.args)
        for pid in PLANTED:
            self.assertIn(f" {pid} ", out, pid)
        code, out, _ = run("demo")
        self.assertEqual(code, 0)
        self.assertIn("Linted 8 files:", out)
        self.assertIn("GR001 ERROR Grant G-102 needs a gift acceptance policy. None is adopted.", out)
        self.assertIn("Coverage: 7 required topics, 5 covered, 2 not covered", out)
        self.assertIn("  OVERDUE   POL-004  v1  due 2025-01-15  -502 days  Treasurer", out)

    def test_clean_files_have_no_findings(self):
        code, out, _ = run(*self.args)
        for name in ("conflict-of-interest.md", "whistleblower.md"):
            self.assertNotIn(name, out)

    def test_review_due_counts(self):
        code, out, _ = run("--format", "json", "--today", "2026-06-01", "review-due", "--register", self.reg)
        self.assertEqual(json.loads(out)["summary"], {"OVERDUE": 1, "DUE SOON": 1})

    def test_input_files_are_not_changed(self):
        before = hashes(self.d)
        run(*self.args)
        run("coverage", "--register", self.reg, "--grants", self.grants, "--today", "2026-06-01")
        run("review-due", "--register", self.reg)
        self.assertEqual(before, hashes(self.d))

    def test_register_command(self):
        out_csv = os.path.join(self.d, "made", "register.csv")
        code, out, err = run("register", os.path.join(self.d, "policies"), "--out", out_csv)
        self.assertEqual(code, 0)
        self.assertIn("volunteer-screening.md", err)
        self.assertIn("Wrote 7 policies", out)


if __name__ == "__main__":
    unittest.main()
