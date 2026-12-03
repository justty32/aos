#!/usr/bin/env python3
"""parts/system.py: system get / set / reset; the next call to the model uses the new prompt; the change goes
with the save."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.settings import DEFAULT_SYSTEM  # noqa: E402
from test_llm import restart_from  # noqa: E402


class TestSystem(unittest.TestCase):
    def test_get_forms(self):
        with helper.Running() as r:
            res = r.tool("system")
            self.assertEqual((res.returncode, res.stdout), (0, DEFAULT_SYSTEM + "\n"))
            self.assertEqual(r.tool("system", "get").stdout, res.stdout)
            first = r.tool("system", "-l").stdout.splitlines()[0]
            self.assertEqual(first, "# from built-in, %d characters, 1 lines" % len(DEFAULT_SYSTEM))
            j = json.loads(r.tool("system", "--json").stdout)
            self.assertEqual((j["system"], j["from"], j["chars"]), (DEFAULT_SYSTEM, "built-in", len(DEFAULT_SYSTEM)))
            self.assertEqual(json.loads(r.tool("system", "get", "--json").stdout)["system"], DEFAULT_SYSTEM)
            self.assertEqual(r.tool("system", "gett").returncode, 2)
            self.assertIn("set [FILE | -]", r.tool("system", "-h").stdout)
            cmds = {c.name: c.away for c in r.agent.reg.commands() if c.top == "system"}
            self.assertEqual(cmds, {"system get": "read", "system set": "spool", "system reset": "spool"})

    def test_set_from_file_and_stdin(self):
        brain = FakeBrain()
        with helper.Running(brain) as r:
            sub = os.path.join(r.tmp, "sub")
            os.mkdir(sub)
            with open(os.path.join(sub, "p.txt"), "w") as f:
                f.write("You are a pirate.\nSay arr.\n")
            res = r.tool("system", "set", "p.txt", cwd=sub)            # relative to the caller
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("27 characters, 2 lines", res.stdout)
            self.assertEqual(r.tool("system").stdout, "You are a pirate.\nSay arr.\n")
            self.assertTrue(r.tool("system", "-l").stdout.startswith("# from runtime, 27 characters, 2 lines\n"))
            r.call("ask", "hi")
            self.assertEqual(brain.calls[-1][0], {"role": "system", "content": "You are a pirate.\nSay arr.\n"})
            self.assertEqual(r.tool("system", "set", input="From stdin.").returncode, 0)
            self.assertEqual(r.tool("system", "set", "-", input="From dash.").returncode, 0)
            r.call("ask", "again")
            self.assertEqual(brain.calls[-1][0]["content"], "From dash.")
            self.assertEqual(r.state()["aos_name"], "agent")

    def test_set_errors_change_nothing(self):
        with helper.Running() as r:
            r.tool("system", "set", input="Keep me.")
            open(os.path.join(r.tmp, "empty"), "w").close()
            with open(os.path.join(r.tmp, "latin"), "wb") as f:
                f.write(b"caf\xe9")
            for args, inp, code, word in ((["empty"], None, 2, "empty"), ([], "  \n\t", 2, "empty"),
                                          (["missing"], None, 1, "cannot read missing"),
                                          (["a", "b"], None, 2, "one FILE"), ([r.tmp], None, 1, "directory"),
                                          (["latin"], None, 2, "not UTF-8"), ([""], None, 2, "empty")):
                res = r.tool("system", "set", *args, input=inp)
                self.assertEqual(res.returncode, code, (args, res.stderr))
                self.assertIn(word, res.stderr)
                self.assertEqual(r.tool("system").stdout, "Keep me.\n")

    def test_reset_and_the_save(self):
        with helper.Running(system="From the option.") as r:
            r.tool("system", "set", input="Changed.")
            res = r.tool("system", "reset")
            self.assertEqual(res.stdout, "system prompt reset: from option, 16 characters\n")
            self.assertEqual(r.tool("system").stdout, "From the option.\n")
            self.assertIn("unchanged", r.tool("system", "reset").stdout)
            r.tool("system", "set", input="Saved one.")
            r.call("ctl", "save")
            with restart_from(r) as r2:
                self.assertEqual(r2.tool("system").stdout, "Saved one.\n")
                self.assertTrue(r2.tool("system", "-l").stdout.startswith("# from save,"))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
