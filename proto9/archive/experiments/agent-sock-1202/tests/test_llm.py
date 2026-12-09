#!/usr/bin/env python3
"""parts/llm.py: llm ls / set / rm / reset; the extra fields and the timeout reach the HTTP brain from the next
call on (also inside a turn, without stopping it); the key is never shown or saved; changes go with the save."""
import json
import os
import shutil
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
import core.text  # noqa: E402
import fakellm  # noqa: E402
from core.brain_http import HttpBrain  # noqa: E402

SECRET = "sk-test-0123456789abcdef"


def rows(out):
    return {line.split("\t")[0]: line.split("\t")[1:] for line in out.splitlines()}


def restart_from(r, **kw):
    """A new agent in a fresh work area holding r's saved.jsonl (as if started again with no options)."""
    r2 = helper.Running(**kw)
    os.mkdir(os.path.join(r2.tmp, ".aos"), 0o700)
    os.mkdir(os.path.join(r2.tmp, ".aos/agent"), 0o700)
    shutil.copy(os.path.join(r.tmp, ".aos/agent/saved.jsonl"), os.path.join(r2.tmp, ".aos/agent/saved.jsonl"))
    return r2


class TestLlm(unittest.TestCase):
    def setUp(self):
        self.llm = fakellm.FakeLLM().start()

    def tearDown(self):
        self.llm.stop()

    def http(self):
        url = self.llm.url
        return dict(brain=HttpBrain(url, "m1"), model="m1", llm_url=url,
                    make_brain=lambda s: HttpBrain(s.get("llm_url"), s.get("model"), s.secret()))

    def bodies(self):
        return [q["body"] for q in self.llm.requests]

    def test_ls_forms_and_errors(self):
        with helper.Running(**self.http()) as r:
            res = r.tool("llm")
            self.assertEqual(res.returncode, 0, res.stderr)
            t = rows(res.stdout)
            self.assertEqual(list(t), ["model", "llm_url", "api_key", "llm_timeout", "context_window"])
            self.assertEqual(t["model"], ["m1", "option"])
            self.assertEqual(t["api_key"], ["(not set)", "-"])
            self.assertEqual(t["llm_timeout"], ["300", "start"])
            self.assertEqual(t["context_window"], ["-", "-"])
            self.assertEqual(r.tool("llm", "ls").stdout, res.stdout)
            self.assertEqual(len(r.tool("llm", "-l").stdout.splitlines()[0].split("\t")), 4)
            j = json.loads(r.tool("llm", "--json").stdout)                 # --json goes to llm ls
            self.assertEqual(json.loads(r.tool("llm", "ls", "--json").stdout), j)
            self.assertEqual(j["model"], {"value": "m1", "from": "option"})
            self.assertEqual(j["api_key"], {"set": False, "sent": False, "from": None})
            self.assertEqual(r.tool("llm", "sett").returncode, 2)
            self.assertEqual(r.tool("llm", "-x").returncode, 2)
            h = r.tool("llm", "-h")
            self.assertEqual(h.returncode, 0)
            self.assertIn("set KEY=VALUE", h.stdout)
            self.assertIn("rm KEY", r.tool("llm", "rm", "-h").stdout)
            cmds = {c.name: c.away for c in r.agent.reg.commands() if c.top == "llm"}
            self.assertEqual(cmds, {"llm ls": "read", "llm set": "spool", "llm rm": "spool", "llm reset": "spool"})

    def test_set_is_all_or_none(self):
        with helper.Running() as r:
            res = r.tool("llm", "set", "temperature=0.5", "context_window=8000", "stop=[\"END\"]")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(rows(res.stdout), {"temperature": ["0.5", "runtime"],
                                                "context_window": ["8000", "runtime"], "stop": ['["END"]', "runtime"]})
            for bad, word in ((["temperature=0.1", "bogus=1"], "no setting 'bogus'"),
                              (["temperature=0.1", "max_tokens=0"], "max_tokens must be a integer >= 1"),
                              (["temperature=3"], "from 0 to 2"), (["context_window=lots"], "integer"),
                              (["llm_timeout=0"], "> 0"), (["temperature"], "temperature=VALUE"),
                              (["model="], "non-empty"), (["parallel_tool_calls=yes"], "true|false"), ([], "nothing")):
                res = r.tool("llm", "set", *bad)
                self.assertEqual(res.returncode, 2, bad)
                self.assertIn(word, res.stderr)
            self.assertEqual(rows(r.tool("llm").stdout)["temperature"], ["0.5", "runtime"])
            self.assertEqual(r.tool("llm", "rm", "nope").returncode, 2)
            self.assertEqual(r.tool("llm", "rm").returncode, 2)
            self.assertEqual(r.tool("llm", "reset", "x").returncode, 2)

    def test_extras_timeout_reach_the_endpoint(self):
        with helper.Running(**self.http()) as r:
            r.call("ask", "one")
            self.assertNotIn("temperature", self.bodies()[-1])
            r.tool("llm", "set", "temperature=0.2", "max_tokens=50", "llm_timeout=7", "seed=3")
            r.call("ask", "two")
            b = self.bodies()[-1]
            self.assertEqual((b["temperature"], b["max_tokens"], b["seed"], b["model"]), (0.2, 50, 3, "m1"))
            self.assertEqual(r.agent.brain.timeout, 7)
            self.assertEqual(rows(r.tool("llm", "rm", "temperature", "llm_timeout").stdout),
                             {"temperature": ["-", "-"], "llm_timeout": ["300", "start"]})
            self.assertEqual(r.agent.brain.timeout, 300)
            r.call("ask", "three")
            self.assertNotIn("temperature", self.bodies()[-1])
            self.assertEqual(self.bodies()[-1]["max_tokens"], 50)
            res = r.tool("llm", "set", "model=m2")
            self.assertEqual(res.returncode, 0, res.stderr)
            r.call("ask", "four")
            self.assertEqual((self.bodies()[-1]["model"], self.bodies()[-1]["max_tokens"]), ("m2", 50))
            self.assertEqual(rows(r.tool("llm", "reset").stdout)["model"], ["m1", "option"])
            r.call("ask", "five")
            self.assertEqual(self.bodies()[-1]["model"], "m1")
            self.assertNotIn("max_tokens", self.bodies()[-1])

    def test_change_inside_a_turn(self):
        with helper.Running(**self.http()) as r:
            r.call("say", "SH:sleep 1")
            r.wait(lambda: r.state()["stage"] == "tool", what="the tool")
            r.tool("llm", "set", "temperature=1")
            r.wait(lambda: r.state()["turns"] == 1, what="the turn")
            self.assertEqual(r.agent.loop.result(1)["status"], "done")
            self.assertEqual([b.get("temperature") for b in self.bodies()], [None, 1])

    def test_bad_url_is_refused(self):
        with helper.Running(**self.http()) as r:
            res = r.tool("llm", "set", "max_tokens=9", "llm_url=ftp://x")
            self.assertEqual(res.returncode, 1)
            self.assertIn("nothing changed", res.stderr)
            t = rows(r.tool("llm").stdout)
            self.assertEqual((t["llm_url"][1], "max_tokens" in t), ("option", False))

    def test_key_set_never_shown_or_saved(self):
        logs = []
        core.text.sink = logs.append
        try:
            with helper.Running(**self.http()) as r:
                res = r.tool("llm", "set", "api_key=-", input=SECRET + "\n")
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(rows(res.stdout), {"api_key": ["(set, sent)", "runtime"]})
                r.call("ask", "hi")
                self.assertEqual(self.llm.requests[-1]["auth"], "Bearer " + SECRET)
                r.tool("llm", "set", "api_key=" + SECRET + "x", "bogus=" + SECRET)
                r.tool("llm", "set", "api_key=bad\x01key")
                outs = [r.tool("llm", *a) for a in (("ls",), ("-l",), ("--json",))]
                r.call("ctl", "save")
                with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                    saved = f.read()
                state = json.dumps(r.state())
                self.assertEqual(rows(r.tool("llm", "rm", "api_key").stdout)["api_key"], ["(not set)", "-"])
                r.call("ask", "again")
                self.assertIsNone(self.llm.requests[-1]["auth"])
        finally:
            core.text.sink = None
        for text in [o.stdout + o.stderr for o in outs] + [saved, state, "\n".join(map(str, logs))]:
            self.assertNotIn(SECRET, text)

    def test_changes_go_with_the_save(self):
        with helper.Running(**self.http()) as r:
            r.tool("llm", "set", "context_window=4096", "temperature=0.7", "model=m9", "llm_timeout=30")
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                head = json.loads(f.readline())
            self.assertEqual(head["parts"]["llm"], {"context_window": 4096, "temperature": 0.7, "llm_timeout": 30})
            self.assertEqual(head["def"]["model"], "m9")
            with restart_from(r, brain=HttpBrain(self.llm.url, "m9")) as r2:
                t = rows(r2.tool("llm").stdout)
                self.assertEqual((t["context_window"], t["temperature"], t["model"], t["llm_timeout"]),
                                 (["4096", "save"], ["0.7", "save"], ["m9", "save"], ["30", "save"]))
                r2.call("ask", "x")
                self.assertEqual(self.bodies()[-1]["temperature"], 0.7)
                r2.tool("llm", "set", "temperature=0.1")
                r2.call("ctl", "load")                   # a load keeps the settings, as it does for model
                self.assertEqual(rows(r2.tool("llm").stdout)["temperature"], ["0.1", "runtime"])
                r2.tool("llm", "rm", "temperature")      # a saved extra field goes too
                self.assertNotIn("temperature", rows(r2.tool("llm").stdout))


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
