#!/usr/bin/env python3
"""tools (parts/tools.py): ls / get / add / rm / reset, the checks on add, the table the brain gets (also changed in
the middle of a turn), ctl state, the save."""
import json
import os
import stat
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402

# the tools the parts give the model: shell, read, write, edit, then those of later parts (goal, ...)
BUILTIN = [d["function"]["name"] for d in helper.Running().make_only().reg.model_tools()]
OTHERS = BUILTIN[4:]


def tool_msg(name, args, cid="c1"):
    return {"content": None, "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": name, "arguments": json.dumps(args)}}]}


def script(directory, name, body, mode=0o755):
    path = os.path.join(directory, name)
    with open(path, "w") as f:
        f.write("#!%s\n%s" % (sys.executable, body))
    os.chmod(path, mode)
    return path


ECHO = "import sys, json\na = json.loads(sys.stdin.readline())\nprint('got', json.dumps(a, sort_keys=True))\n"


def names(r):
    return [d["function"]["name"] for d in r.agent.reg.model_tools()]


class TestTools(unittest.TestCase):
    def test_ls_get_and_usage(self):
        with helper.Running() as r:
            res = r.tool("tools")
            self.assertEqual(res.returncode, 0, res.stderr)
            lines = res.stdout.splitlines()
            self.assertEqual([x.split()[0] for x in lines], BUILTIN)
            self.assertTrue(all(x.split()[1] == "built-in" for x in lines))
            self.assertEqual(r.tool("tools", "ls").stdout, res.stdout)
            self.assertIn("    parameters: {", r.tool("tools", "-l").stdout)
            js = json.loads(r.tool("tools", "ls", "--json").stdout)
            self.assertEqual([t["name"] for t in js["tools"]], BUILTIN)
            got = json.loads(r.tool("tools", "get", "shell").stdout)
            self.assertEqual(got, r.agent.reg.model_tools()[0])
            self.assertEqual(r.tool("tools", "get", "nope").returncode, 1)
            self.assertEqual(r.tool("tools", "get").returncode, 2)
            self.assertEqual(r.tool("tools", "frob").returncode, 2)
            self.assertEqual(r.tool("tools", "ls", "-x").returncode, 2)
            self.assertEqual(r.tool("tools", "ls", "-l", "--json").returncode, 2)
            h = r.tool("tools", "-h")
            self.assertEqual(h.returncode, 0)
            self.assertTrue(h.stdout.startswith("usage: tools"))
            self.assertEqual(r.tool("tools", "add", "-h").stdout, h.stdout)
            self.assertEqual(r.state()["tools"], {"names": BUILTIN, "added": [], "removed": []})

    def test_add_checks(self):
        with helper.Running() as r:
            sub = os.path.join(r.tmp, "sub")
            os.mkdir(sub)
            script(sub, "echo.py", ECHO)
            script(sub, "noexec.py", ECHO, mode=0o644)
            t = lambda *a: r.tool("tools", "add", *a, cwd=sub)   # noqa: E731
            self.assertEqual(t("missing.py").returncode, 1)
            res = t("./noexec.py")
            self.assertEqual(res.returncode, 1)
            self.assertIn("not executable", res.stderr)
            self.assertEqual(t(sub).returncode, 1)                          # a directory
            self.assertEqual(t("-n", "bad name", "./echo.py").returncode, 1)
            self.assertEqual(t("-n", "x" * 65, "./echo.py").returncode, 1)
            self.assertEqual(t("-n", "shell", "./echo.py").returncode, 1)  # taken
            self.assertEqual(t("--params", "{not json", "./echo.py").returncode, 1)
            self.assertEqual(t("--params", '{"type": "string"}', "./echo.py").returncode, 1)
            self.assertEqual(t("--params", "nofile.json", "./echo.py").returncode, 1)
            self.assertEqual(t("--timeout-s", "0", "./echo.py").returncode, 1)
            self.assertEqual(t("--frob", "./echo.py").returncode, 2)
            self.assertEqual(t("-n").returncode, 2)
            self.assertEqual(t().returncode, 2)
            self.assertEqual(names(r), BUILTIN)
            res = t("echo.py", "--fixed", "x y")                            # a bare name in the caller's cwd
            self.assertEqual(res.returncode, 0, res.stderr)
            got = json.loads(r.tool("tools", "get", "echo").stdout)
            self.assertEqual(got["command"], [os.path.join(sub, "echo.py"), "--fixed", "x y"])
            self.assertEqual(got["function"]["parameters"], {"type": "object", "properties": {}})
            self.assertEqual(got["timeout_s"], 60.0)
            self.assertEqual(t("echo.py").returncode, 1)                     # same name again
            with open(os.path.join(sub, "p.json"), "w") as f:
                json.dump({"type": "object", "properties": {"q": {"type": "string"}}}, f)
            res = t("--replace", "-n", "echo", "--desc", "Echo it.", "--params", "p.json", "--timeout-s", "5",
                    "echo.py")
            self.assertEqual(res.returncode, 0, res.stderr)
            got = json.loads(r.tool("tools", "get", "echo").stdout)
            self.assertEqual((got["function"]["description"], got["timeout_s"]), ("Echo it.", 5.0))
            self.assertEqual(got["function"]["parameters"]["properties"], {"q": {"type": "string"}})
            on_path = r.tool("tools", "add", "-n", "true_", "true")         # found on PATH
            self.assertEqual(on_path.returncode, 0, on_path.stderr)
            self.assertTrue(os.path.isabs(json.loads(r.tool("tools", "get", "true_").stdout)["command"][0]))
            self.assertEqual(names(r), BUILTIN + ["echo", "true_"])

    def test_definition_file(self):
        with helper.Running() as r:
            script(r.tmp, "w.py", ECHO)
            spec = {"name": "weather", "description": "The weather.", "command": ["./w.py", "a"], "timeout_s": 3,
                    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}}}
            with open(os.path.join(r.tmp, "w.json"), "w") as f:
                json.dump(spec, f)
            res = r.tool("tools", "add", "w.json")
            self.assertEqual(res.returncode, 0, res.stderr)
            got = json.loads(r.tool("tools", "get", "weather").stdout)
            self.assertEqual(got["command"], [os.path.join(r.tmp, "w.py"), "a"])
            self.assertEqual(r.tool("tools", "add", "-n", "x", "w.json").returncode, 2)
            self.assertEqual(r.tool("tools", "add", "w.json").returncode, 1)    # taken
            with open(os.path.join(r.tmp, "g.json"), "w") as f:                 # what get prints goes back in
                json.dump(dict(got, timeout_s=9), f)
            self.assertEqual(r.tool("tools", "add", "--replace", "g.json").returncode, 0)
            self.assertEqual(r.agent.parts["tools"].added["weather"]["timeout_s"], 9.0)
            for bad in ({"name": "a", "command": ["./w.py"], "colour": 1}, {"name": "a"}, [1], {"command": []}):
                with open(os.path.join(r.tmp, "b.json"), "w") as f:
                    json.dump(bad, f)
                self.assertEqual(r.tool("tools", "add", "b.json").returncode, 1, bad)
            with open(os.path.join(r.tmp, "b.json"), "w") as f:
                f.write("{")
            self.assertEqual(r.tool("tools", "add", "b.json").returncode, 1)

    def test_rm_reset_and_the_brain(self):
        seen = []

        def look(messages, tools):
            seen.append([t["function"]["name"] for t in tools])
            return {"content": "ok"}
        brain = FakeBrain([look, tool_msg("shell", {"command": "echo hi"}), look, look])
        with helper.Running(brain) as r:
            script(r.tmp, "e.py", ECHO)
            r.tool("tools", "add", "./e.py")
            r.call("ask", "one")
            self.assertEqual(seen[-1], BUILTIN + ["e"])
            res = r.tool("tools", "rm", "shell", "read")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(r.tool("tools", "rm", "shell").returncode, 1)
            self.assertEqual(r.tool("tools", "rm").returncode, 2)
            out = r.tool("tools").stdout
            self.assertIn("removed: shell read", out)
            self.assertEqual(r.state()["tools"], {"names": ["write", "edit"] + OTHERS + ["e"], "added": ["e"],
                                                  "removed": ["shell", "read"]})
            res = r.call("ask", "two")                      # the model asks for shell anyway
            self.assertEqual(seen[-1], ["write", "edit"] + OTHERS + ["e"])
            tool_res = [m for m in brain.calls[-1] if m.get("role") == "tool"][-1]["content"]
            self.assertTrue(tool_res.startswith("error: no such tool 'shell'"), tool_res)
            r.tool("tools", "rm", "e")
            r.tool("tools", "add", "-n", "edit", "--replace", "./e.py")     # an added one in place of a built-in
            self.assertEqual(r.state()["tools"]["removed"], ["shell", "read", "edit"])
            res = r.tool("tools", "reset")
            self.assertEqual(res.stdout, "tools: %s\n" % " ".join(BUILTIN))
            self.assertEqual(names(r), BUILTIN)
            self.assertEqual(r.state()["tools"], {"names": BUILTIN, "added": [], "removed": []})
            r.call("ask", "three")
            self.assertEqual(seen[-1], BUILTIN)

    def test_change_in_the_middle_of_a_turn(self):
        seen = []

        def look(messages, tools):
            seen.append([t["function"]["name"] for t in tools])
            return {"content": "ok"}
        brain = FakeBrain([None, look])
        with helper.Running(brain) as r:
            use = os.path.join(r.agent.dir, "tools")
            brain.script[0] = tool_msg("shell", {"command": "'%s' rm read write" % use})   # the model removes them
            res = r.call("ask", "go")
            self.assertEqual(res[-1]["answer"], "ok")
            out = json.loads([m for m in brain.calls[-1] if m.get("role") == "tool"][-1]["content"])
            self.assertEqual(out["exit_code"], 0, out)
            self.assertEqual(seen, [["shell", "edit"] + OTHERS])     # the next round of the same turn

    def test_save_and_load(self):
        with helper.Running() as r:
            script(r.tmp, "e.py", ECHO)
            r.tool("tools", "add", "-n", "echo", "--timeout-s", "7", "./e.py", "k")
            r.tool("tools", "rm", "shell")
            self.assertTrue(r.state()["dirty"])
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                saved = json.loads(f.readline())["parts"]["tools"]
            self.assertEqual(saved["removed"], ["shell"])
            self.assertEqual(saved["added"][0]["command"], [os.path.join(r.tmp, "e.py"), "k"])
            r.tool("tools", "reset")
            self.assertEqual(names(r), BUILTIN)
            r.call("ctl", "load")
            self.assertEqual(names(r), ["read", "write", "edit"] + OTHERS + ["echo"])
            self.assertEqual(r.agent.parts["tools"].added["echo"]["timeout_s"], 7.0)
            t = r.agent.parts["tools"]
            r.on_loop(lambda: t.load(None))
            self.assertEqual(names(r), BUILTIN)
            r.on_loop(lambda: t.load({"added": [{"name": "shell", "command": ["/bin/true"]}, {"name": "bad name"},
                                                {"name": "ok", "command": ["/nonexistent/x"]}],
                                      "removed": ["nope"]}))
            self.assertEqual(names(r), BUILTIN + ["ok"])     # the clash and the bad one skipped; ok kept


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
