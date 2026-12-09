#!/usr/bin/env python3
"""Start-up rules without --dir: what wins (options, --def, the save, the environment); --def forms.

Moved from test_agentd.py (round 8); the tests are as they were there."""
import os
import shutil
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from helper_base import Round6  # noqa: E402
from helper_sock import agentd, ctl, users, slurp, wait_up, write_json  # noqa: E402


class TestRound6(Round6):
    """Round 6: the agent's cwd is its work area; .aos/agent there (running, proc, use, the save); the per-process
    directory under $XDG_RUNTIME_DIR/aos/proc/PID; the start-up rules; --def; a second agent in the same folder."""

    def test_startup_rules_and_precedence(self):
        url = self.llm.url
        sysfile = os.path.join(self.tmp, "sys.txt")
        with open(sysfile, "w") as f:
            f.write("SYSTEM FROM OPTION")
        deff = os.path.join(self.tmp, "def.json")
        write_json(deff, {"name": "dee", "model": "def-model", "system": "SYSTEM FROM DEF"})
        key = "sk-ROUND6-KEY-0123"
        env = {"OPENAI_BASE_URL": url, "AOS_AGENT_MODEL": "env-model", "OPENAI_API_KEY": key}
        # neither --def nor --load, no save: a new agent from the environment and the built-in defaults
        p = self.agent(env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["brain"]["model"]), ("agent", 0, "env-model"))
        self.assertEqual(self.ask("one")["answer"], "fake: one")
        self.assertEqual(self.sent(), (agentd.DEFAULT_SYSTEM, "env-model"))
        ctl(self.use, "save")
        self.stop(p)
        self.assertEqual(self.head()["def"], {"name": "agent", "system": agentd.DEFAULT_SYSTEM, "model": "env-model",
                                              "llm_url": url, "autosave": None})
        self.assertEqual(self.head()["aos_agent_save"], 2)
        self.assertNotIn(key, slurp(self.wsf))                                 # never the key
        # options win over the save and the environment; the save is still read
        p = self.agent("--name", "opt", "--model", "opt-model", "--system", sysfile, "--autosave", "30", env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["autosave"], st["brain"]["model"]), ("opt", 1, 30, "opt-model"))
        self.ask("two")
        self.assertEqual(self.sent(), ("SYSTEM FROM OPTION", "opt-model"))
        ctl(self.use, "save")
        self.stop(p)
        # nothing given again: the save brings back the same agent (its definition beats the environment)
        p = self.agent(env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["autosave"], st["brain"]["model"], st["dirty"]),
                         ("opt", 2, 30, "opt-model", False))
        self.assertEqual(users(self.use), ["one", "two"])
        self.ask("three")
        self.assertEqual(self.sent(), ("SYSTEM FROM OPTION", "opt-model"))
        self.stop(p)                                                           # autosave on: saved first
        self.assertEqual(self.head()["turns"], 3)
        # --def only: a new agent from the definition; the save is not read (and stays as it is)
        p = self.agent("--def", deff, env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["autosave"], st["brain"]["model"]), ("dee", 0, None, "def-model"))
        self.ask("new")
        self.assertEqual(self.sent(), ("SYSTEM FROM DEF", "def-model"))
        self.stop(p)
        self.assertEqual(self.head()["turns"], 3)
        self.assertIn("not reading %s: --def starts a new agent" % self.wsf, self.err())
        # an option beats --def
        p = self.agent("--def", deff, "--model", "cli-model", env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["brain"]["model"]), ("dee", "cli-model"))
        self.stop(p)
        # --load only: that save, with the definition it recorded
        snap = os.path.join(self.tmp, "snap")
        os.mkdir(snap, 0o700)
        shutil.copy(self.wsf, os.path.join(snap, "saved.jsonl"))
        p = self.agent("--load", snap, env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["brain"]["model"], st["dirty"]), ("opt", 3, "opt-model", True))
        self.stop(p)                                                           # autosave 30 (recorded): saved
        # both: the definition from --def, the conversation from --load; what --def leaves out, from the save
        deff2 = os.path.join(self.tmp, "def2.json")
        write_json(deff2, {"name": "both", "model": "both-model"})
        p = self.agent("--def", deff2, "--load", snap, env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["autosave"], st["brain"]["model"]), ("both", 3, 30, "both-model"))
        self.ask("four")
        self.assertEqual(self.sent(), ("SYSTEM FROM OPTION", "both-model"))
        self.stop(p)
        # --no-load: empty, settings from the environment and the built-in defaults
        p = self.agent("--no-load", env=env)
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["turns"], st["autosave"], st["brain"]["model"]), ("agent", 0, None, "env-model"))
        self.stop(p)
        self.assertNotIn(key, self.err())

    def test_def_file_and_directory_forms(self):
        env = {"OPENAI_BASE_URL": self.llm.url}
        d = os.path.join(self.tmp, "defdir")
        os.makedirs(os.path.join(d, ".aos", "decl", "aos", "agent", "def"))
        os.makedirs(os.path.join(d, "conf"))
        with open(os.path.join(d, ".aos", "decl", "aos", "agent", "def", "path"), "w") as f:
            f.write("conf/agent.json\nanything after the first line is not read\n")
        write_json(os.path.join(d, "conf", "agent.json"), {"name": "from-dir", "model": "dir-model",
                                                           "system_file": "prompt.txt", "autosave": 5})
        with open(os.path.join(d, "conf", "prompt.txt"), "w") as f:
            f.write("PROMPT FROM A FILE")
        p = self.agent("--def", "../defdir", env=env)                          # relative: from the cwd
        st = wait_up(self.use, proc=p)
        self.assertEqual((st["aos_name"], st["autosave"], st["brain"]["model"]), ("from-dir", 5, "dir-model"))
        self.ask("hi")
        self.assertEqual(self.sent(), ("PROMPT FROM A FILE", "dir-model"))
        self.stop(p)                                                           # autosave 5: saved first
        self.assertEqual(self.head()["def"]["system"], "PROMPT FROM A FILE")
        bad = os.path.join(self.tmp, "bad.json")
        empty = os.path.join(self.tmp, "nodecl")
        os.mkdir(empty)
        cases = [(empty, None, "is a directory without the declaration .aos/decl/aos/agent/def/path"),
                 (bad, {"nmae": "x", "model": "m"}, "has unknown keys nmae; known keys: system, system_file, model, "
                                                    "llm_url, name, autosave"),
                 (bad, {"system": "a", "system_file": "b"}, "gives both system and system_file"),
                 (bad, {"system_file": "missing.txt"}, "cannot read the system prompt file"),
                 (bad, {"autosave": 0.5}, "autosave must be a number of seconds >= 1"),
                 (bad, {"model": 3}, "model must be a non-empty string"),
                 (bad, [1], "must hold a JSON object"),
                 (bad, "not json", "is not JSON"),
                 (os.path.join(self.tmp, "missing.json"), None, "cannot read the definition file")]
        for path, content, why in cases:
            if content == "not json":
                with open(path, "w") as f:
                    f.write("{oops")
            elif content is not None:
                write_json(path, content)
            err = self.refused("--def", path, "--brain", "echo")
            self.assertIn(why, err)
        with open(os.path.join(d, ".aos", "decl", "aos", "agent", "def", "path"), "w") as f:
            f.write("conf/nothing.json\n")
        self.assertIn("cannot read the definition file %s" % os.path.join(d, "conf", "nothing.json"),
                      self.refused("--def", d, "--brain", "echo"))
        self.assertEqual(os.listdir(self.wad), ["saved.jsonl"])               # refused before anything was made


if __name__ == "__main__":
    unittest.main(verbosity=2)
