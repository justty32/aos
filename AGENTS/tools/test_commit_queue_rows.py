#!/usr/bin/env python3
# Tests for commit_queue.py: the new-category gate, day/month rows from README first lines, and the shared working-tree merge.
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from test_commit_queue_book import Base, dumps  # noqa: E402


class T(Base):
    def test_gate_new_category(self):
        self.mig()
        hub = self.hj("AGENTS/progress.json")
        hub["freeze"]["cold"] = {"$ref": "progress/cold.json"}
        self.put({"AGENTS/progress.json": dumps(hub), "AGENTS/progress/cold.json": dumps({"_title": "c", "z1": ["any"], "_n": 1})})
        self.ok([], files=["AGENTS/progress.json", "AGENTS/progress/cold.json"])
        self.assertEqual(self.hj("AGENTS/progress/cold.json")["z1"], ["any"])
        self.put({"AGENTS/progress/bad.json": dumps({"Bad Key": 1})})
        self.assertEqual(self.code([], files=["AGENTS/progress/bad.json"])[0], 3)

    def line(self, text, name="foo"):
        self.put({f"thinking/2026-12/20/{name}/README.md": text})
        return [f"thinking/2026-12/20/{name}/README.md"]

    def test_day_month_rows(self):
        self.ok([], files=self.line("這夾是討論紀錄：定了 A | 還剩 B\n\n# body\n"))
        day = self.head("thinking/2026-12/20/README.md")
        self.assertIn("| [foo](foo/README.md) | 定了 A ｜ 還剩 B |", day)
        self.assertIn("| [2026-12-20](20/README.md) | 2 | foo |", self.head("thinking/2026-12/README.md"))
        self.assertIn("| [2026-12-19](19/README.md) | 1 | x |", self.head("thinking/2026-12/README.md"))

    def test_explicit_wins(self):
        op = {"op": "day_upsert", "date": "2026-12-20", "name": "foo", "link": "foo/README.md", "summary": "explicit"}
        self.ok([op], files=self.line("auto sentence\n"))
        self.assertIn("| [foo](foo/README.md) | explicit |", self.head("thinking/2026-12/20/README.md"))

    def test_heading_first_line_warns(self):
        r = self.ok([], files=self.line("# Title\nbody\n") + [self.put({"x.md": "x"}) or "x.md"])
        self.assertTrue(any("no day row" in w for w in r["warnings"]))
        self.assertNotIn("foo/README.md", self.head("thinking/2026-12/20/README.md"))

    def test_other_lines_working_edit_survives(self):
        p = self.repo + "/AGENTS/progress/doing-a.json"
        with open(p) as f:
            old = f.read()
        self.put({"AGENTS/progress/doing-a.json": old.replace('"_title"', '"_note": "mine",\n  "_title"')})      # uncommitted, old format
        r = self.ok([{"op": "progress_set", "key": "a1", "value": "x"}])
        with open(p) as f:
            cur = f.read()
        self.assertIn('"_note": "mine"', cur)
        self.assertIn('"a1": "x"', cur)
        self.assertNotIn('"open":', cur)
        self.assertTrue(any("uncommitted edits" in w for w in r["warnings"]))


if __name__ == "__main__":
    unittest.main()
