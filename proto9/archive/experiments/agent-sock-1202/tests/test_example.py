#!/usr/bin/env python3
"""The example part of parts/README.md (tests/part_note.py) works, and README shows exactly that code."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
import part_note  # noqa: E402


class TestExample(unittest.TestCase):
    def test_note_part(self):
        with helper.Running(parts=[part_note]) as r:
            res = r.tool("note", "buy", "milk")
            self.assertEqual((res.returncode, res.stdout), (0, "buy milk\n"))
            self.assertEqual(r.tool("note").stdout, "buy milk\n")
            self.assertEqual(r.tool("note", "-h").stdout, "usage: note [TEXT]\nRemember TEXT; print the note.\n")
            self.assertEqual(r.tool("note", "-x").returncode, 2)
            r.call("ask", "hello")
            self.assertEqual(r.state()["note"], {"text": "buy milk", "turns_seen": 1})
            with open(os.path.join(r.agent.dir, "note.in"), "w") as f:
                f.write("from the pipe\n")
            r.wait(lambda: r.state()["note"]["text"] == "from the pipe", what="note.in")
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                self.assertEqual(json.loads(f.readline())["parts"], {"note": {"text": "from the pipe"}})
            r.agent.parts["part_note"].text = "changed"
            r.call("ctl", "load")
            self.assertEqual(r.tool("note").stdout, "from the pipe\n")

    def test_readme_shows_this_code(self):
        with open(os.path.join(helper.HERE, "parts", "README.md")) as f:
            readme = f.read()
        with open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "part_note.py")) as f:
            self.assertIn(f.read(), readme)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
