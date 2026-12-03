import unittest

from helpers import check, ids, text
from policyctl.parse import parse_text


class ParseTests(unittest.TestCase):
    def test_front_matter(self):
        p = parse_text("f.md", text(title='"Quoted Title"'))
        self.assertEqual(p.fm["title"], "Quoted Title")
        self.assertEqual(p.fm["policy_id"], "POL-001")
        self.assertEqual(p.fm_line["policy_id"], 2)

    def test_missing_front_matter(self):
        self.assertIsNone(parse_text("f.md", text(fm=False)).fm)
        self.assertEqual(ids(check(text(fm=False))), ["PC001"])
        # an opening --- with no closing --- also counts as missing
        self.assertIsNone(parse_text("f.md", "---\ntitle: x\n# Heading\n").fm)

    def test_headings_with_numbers(self):
        p = parse_text("f.md", "# T\n\n## 1. Purpose\n\ntext\n\n### 2.1) Scope\n\ntext\n")
        self.assertEqual([s.key for s in p.sections], ["t", "purpose", "scope"])

    def test_section_order(self):
        src = text(sections=["Purpose", "Policy", "Scope", "Responsibilities", "Review"])
        found = check(src)
        self.assertEqual(ids(found), ["PC011"])
        self.assertIn("'Scope'", found[0].message)

    def test_empty_section(self):
        found = check(text(bodies={"Scope": ""}))
        self.assertEqual(ids(found), ["PC012"])

    def test_draft_resolution_rule(self):
        self.assertEqual(ids(check(text(status="draft", board_resolution=""))), [])
        self.assertEqual(ids(check(text(status="retired", board_resolution=""))), ["PC002"])


if __name__ == "__main__":
    unittest.main()
