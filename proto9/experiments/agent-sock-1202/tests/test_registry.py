#!/usr/bin/env python3
"""Registry (core/registry.py) and part loading (core/parts.py): the five kinds, order, -h, the description file
made from `about`, a tool per command, NAME.in for pipe=True, a broken part names its file."""
import os
import stat
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.errors import SetupError  # noqa: E402
from core.registry import Registry  # noqa: E402


async def nothing(agent, call):
    call.out("ran %s %s\n" % (call.name, " ".join(call.args)))
    return 0


def greet_part(agent):
    agent.reg.command("greet", nothing, pipe=True, usage="usage: greet [NAME]\nSay hello.",
                      about="greet NAME     say hello (a test part)", away="read")
    agent.reg.command("ctl hello", nothing, usage="hello", about="hello             a test subcommand")


class TestRegistry(unittest.TestCase):
    def test_refusals_and_order(self):
        reg = Registry()
        reg.command("ctl b", nothing, usage="b")
        reg.command("ctl a", nothing, usage="a", before="ctl b")
        reg.command("ctl c", nothing, usage="c SECONDS|off")
        self.assertEqual(reg.group_usage("ctl"), "a, b, c SECONDS|off")
        for bad in (lambda: reg.command("ctl a", nothing),                # twice
                    lambda: reg.command("ctl", nothing),                  # a group already
                    lambda: reg.command("x y z", nothing),                # three words
                    lambda: reg.command("a/b", nothing),
                    lambda: reg.command("x", nothing, away="later")):
            self.assertRaises(ValueError, bad)
        reg.command("solo", nothing)
        self.assertRaises(ValueError, lambda: reg.command("solo sub", nothing))
        self.assertEqual(reg.tops(), ["ctl", "solo"])
        d = {"type": "function", "function": {"name": "t1", "parameters": {}}}
        reg.model_tool(d, nothing)
        reg.model_tool({"type": "function", "function": {"name": "t0", "parameters": {}}}, nothing, before="t1")
        self.assertEqual([x["function"]["name"] for x in reg.model_tools()], ["t0", "t1"])
        self.assertRaises(ValueError, lambda: reg.model_tool(d, nothing))
        reg.state("f", lambda: 1)
        self.assertRaises(ValueError, lambda: reg.state("f", lambda: 2))
        reg.saved("s", lambda: 1, lambda v: None)
        self.assertRaises(ValueError, lambda: reg.saved("s", lambda: 1, lambda v: None))
        self.assertEqual(reg.find("solo").away, None)

    def test_real_parts_registered(self):
        with helper.Running() as r:                 # at least the round-7 ones (later parts add more)
            reg = r.agent.reg
            self.assertLessEqual({"ask", "ctl", "history.out", "say", "state.out"}, set(reg.tops()))
            self.assertEqual(reg.group_usage("ctl"), "save [DIR], load [DIR], dump, state [--json], cancel, stop, "
                                                     "autosave SECONDS|off, pause, resume")
            self.assertEqual([d["function"]["name"] for d in reg.model_tools()][:4], ["shell", "read", "write", "edit"])
            self.assertLessEqual({"ctl_run", "ctl_save", "files", "say", "shell"}, set(r.agent.parts))
            self.assertLessEqual({"ctl", "say"}, set(reg.pipes()))
            self.assertLessEqual({"ctl save": "spool", "ctl dump": "read", "ctl autosave": "spool",
                                  "ctl pause": "spool", "ctl resume": "spool", "history.out": "read",
                                  "say": "spool"}.items(),
                                 {c.name: c.away for c in reg.commands() if c.away}.items())

    def test_a_part_adds_a_tool_a_pipe_help_and_description(self):
        with helper.Running(parts=[helper.part("greet", greet_part)]) as r:
            d = r.agent.dir
            self.assertTrue(stat.S_ISFIFO(os.stat(os.path.join(d, "greet.in")).st_mode))
            with open(os.path.join(d, "greet"), "rb") as f, open(os.path.join(helper.HERE, "client.py"), "rb") as g:
                self.assertEqual(f.read().split(b"\n", 1)[1], g.read().split(b"\n", 1)[1])   # client.py, renamed
            res = r.tool("greet", "you")
            self.assertEqual((res.returncode, res.stdout), (0, "ran greet you\n"))
            for h in ("-h", "--help"):
                res = r.tool("greet", h)
                self.assertEqual((res.returncode, res.stdout), (0, "usage: greet [NAME]\nSay hello.\n"))
            res = r.tool("ctl", "-h")
            self.assertIn("| hello", res.stdout.split("\n")[0])
            self.assertIn("hello             a test subcommand", res.stdout)
            res = r.tool("ctl", "hello", "-h")
            self.assertEqual(res.stdout, "usage: ctl hello\nhello             a test subcommand\n")
            self.assertEqual(r.tool("ctl", "hello", "x").stdout, "ran ctl x\n")
            with open(os.path.join(d, ".aos/decl/aos/description")) as f:
                desc = f.read()
            self.assertIn("  greet NAME     say hello (a test part)", desc)
            self.assertIn("hello             a test subcommand", desc)
            self.assertIn("greet.in", desc)
            with open(os.path.join(d, "greet.in"), "w") as f:
                f.write("from the pipe\n")
            r.wait(lambda: r.state()["pipes"]["greet.in"] == 1, what="greet.in line")
            res = r.tool("ctl", "-x")
            self.assertEqual(res.returncode, 2)
            self.assertIn("unknown option -x", res.stderr)

    def test_broken_parts_name_their_file(self):
        good = "def attach(agent):\n    pass\n"
        cases = {
            "syntax": ("def attach(agent:\n", "cannot be loaded: SyntaxError"),
            "raises": ("def attach(agent):\n    x = 1\n    raise RuntimeError('no way')\n",
                       "attach failed: RuntimeError: no way (line 3)"),
            "noattach": ("X = 1\n", "has no attach(agent)"),
            "import": ("import no_such_module_here\n", "cannot be loaded: ModuleNotFoundError"),
            "twice": ("from core.call import Exit\nasync def run(a, c):\n    return 0\n"
                      "def attach(agent):\n    agent.reg.command('say', run)\n", "command 'say' is registered twice"),
        }
        for name, (src, want) in cases.items():
            with tempfile.TemporaryDirectory(dir=helper.SCRATCH) as pd:
                with open(os.path.join(pd, "a_good.py"), "w") as f:
                    f.write(good)
                with open(os.path.join(pd, "b_%s.py" % name), "w") as f:
                    f.write(src)
                if name == "twice":
                    with open(os.path.join(pd, "a_say.py"), "w") as f:
                        f.write("import sys\nsys.path.insert(0, %r)\nfrom parts.say import attach\n" % helper.HERE)
                with self.assertRaises(SetupError) as cm:
                    helper.Running(parts_dir=pd).make_only()
                self.assertIn(os.path.join(pd, "b_%s.py" % name), str(cm.exception), name)
                self.assertIn(want, str(cm.exception), name)

    def test_main_does_not_start_with_a_broken_part(self):
        """agentd's own parts folder is fixed; a wrapper points core.parts at another folder."""
        import subprocess
        with tempfile.TemporaryDirectory(dir=helper.SCRATCH) as tmp:
            pd = os.path.join(tmp, "parts")
            os.mkdir(pd)
            with open(os.path.join(pd, "bad.py"), "w") as f:
                f.write("def attach(agent):\n    raise ValueError('broken on purpose')\n")
            wrap = os.path.join(tmp, "wrap.py")
            with open(wrap, "w") as f:
                f.write("import sys\nsys.dont_write_bytecode = True\nsys.path.insert(0, %r)\nimport core.parts\n"
                        "core.parts.PARTS_DIR = %r\nimport core.main\nsys.exit(core.main.main())\n"
                        % (helper.HERE, pd))
            r = subprocess.run([sys.executable, wrap, "--brain", "echo"], cwd=tmp, capture_output=True, text=True,
                               env=dict(helper.ENV, XDG_RUNTIME_DIR=tmp), timeout=20)
            self.assertEqual(r.returncode, 1)
            self.assertIn("agentd: error: part %s/bad.py: attach failed: ValueError: broken on purpose" % pd,
                          r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            self.assertFalse(os.path.exists(os.path.join(tmp, ".aos")))     # nothing made


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
