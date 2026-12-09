#!/usr/bin/env python3
"""Round 10: fixes for the fourth review. M1 (Python >= 3.13 removed a file named sock in the work area on stop),
M2 (the model could reset the goal's reminder count and raise its limit), M3 (settings changes were not dirty;
a change while idle did not arm autosave), L1 (a tool_before hook that cannot start let the tool run), L8 (a key
given with OPENAI_BASE_URL=http://user:pass@... was not sent after a restart), L13 (start-up errors showed the
address's password), L9 (--system FIFO hung the start; no size cap)."""
import json
import os
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fixhelp  # noqa: E402
import helper  # noqa: E402
import fakellm  # noqa: E402
import core.text  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.definition import MAX_DEF  # noqa: E402
from core.settings import Settings  # noqa: E402
from parts.hook import Hook  # noqa: E402

KEY = "sk-R10-TEST-SECRET-KEY-0123456789"


def tool_msg(name, args, cid="c1"):
    return {"content": None, "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": name, "arguments": json.dumps(args)}}]}


def tool_results(r):
    return [x["msg"]["content"] for x in r.agent.conv.records if x["msg"]["role"] == "tool"]


def head_of(path):
    with open(path) as f:
        return json.loads(f.readline())


class TestWorkspaceSockSurvives(unittest.TestCase):                   # M1
    def test_file_named_sock_in_the_work_area_is_left_alone(self):
        with fixhelp.Proc() as p:
            mine = os.path.join(p.ws, "sock")
            with open(mine, "w") as f:
                f.write("the user's file\n")
            p.start("--brain", "echo")
            p.up()
            self.assertEqual(p.ask("hi")["answer"], "echo: hi")
            p.stop()
            self.assertEqual(p.procs[-1].returncode, 0)
            self.assertTrue(os.path.exists(mine), os.listdir(p.ws))
            with open(mine) as f:
                self.assertEqual(f.read(), "the user's file\n")


class TestGoalLimitHolds(unittest.TestCase):                          # M2
    def test_model_resume_does_not_reset_the_count(self):
        n = [0]

        def brain(messages, tools):
            n[0] += 1
            return tool_msg("goal", {"op": "resume"}, "c%d" % n[0]) if n[0] % 2 else {"content": "still working"}
        with helper.Running(FakeBrain([brain] * 60)) as r:
            r.tool("goal", "set", "--limit", "2", "never ends")
            r.wait(lambda: r.state()["goal"]["status"] == "paused", 10, "the goal to pause")
            time.sleep(0.3)
            g = r.state()["goal"]
            self.assertEqual((r.agent.conv.count, g["reminders"], g["limit"]), (3, 2, 2))
            r.tool("goal", "resume")                                   # a person may still start it again
            r.wait(lambda: r.agent.conv.count == 6 and r.state()["goal"]["status"] == "paused", 10)

    def test_model_set_keeps_the_count_and_cannot_raise_the_limit(self):
        brain = FakeBrain([{"content": "working"}, tool_msg("goal", {"op": "set", "text": "bigger", "limit": 500}),
                           {"content": "new goal set"}])
        with helper.Running(brain) as r:
            r.tool("goal", "set", "--limit", "2", "small")
            r.wait(lambda: r.state()["goal"]["status"] == "paused", 10, "the goal to pause")
            time.sleep(0.3)
            g = r.state()["goal"]
            self.assertEqual((g["text"], g["limit"], g["reminders"], g["set_by"]), ("bigger", 2, 2, "model"))
            self.assertEqual(r.agent.conv.count, 3)


class TestDirtyAndAutosave(unittest.TestCase):                        # M3
    def test_setting_changes_are_dirty_and_saved_on_stop(self):
        with helper.Running(autosave=3600) as r:
            r.call("ask", "hi")
            for args, inp in ((("system", "set"), "NEW PROMPT"), (("llm", "set", "temperature=0.3"), None),
                              (("llm", "set", "model=other-model"), None), (("llm", "rm", "temperature"), None),
                              (("llm", "set", "context_window=1000"), None)):
                self.assertEqual(r.call("ctl", "save")[-1]["status"], "saved")
                self.assertFalse(r.state()["dirty"])
                res = r.tool(*args, input=inp)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertTrue(r.state()["dirty"], args)
            out = r.request({"op": "ctl", "cmd": "stop"})[-1]
            r.thread.join(10)
            self.assertTrue(out["saved"])
            head = head_of(os.path.join(r.tmp, ".aos", "agent", "saved.jsonl"))
            self.assertEqual((head["def"]["system"], head["def"]["model"]), ("NEW PROMPT", "other-model"))
            self.assertEqual(head["parts"]["llm"], {"context_window": 1000})

    def test_change_while_idle_arms_autosave(self):
        with helper.Running(autosave=1) as r:
            saver = r.agent.parts["ctl_save"]
            self.assertIsNone(saver.handle)
            self.assertEqual(r.tool("hook", "add", "--event", "idle", "true").returncode, 0)
            self.assertTrue(r.state()["dirty"])
            r.wait(lambda: r.state()["autosaves"] == 1, 4, "an autosave without a turn")
            self.assertFalse(r.state()["dirty"])
            r.tool("system", "set", input="ANOTHER PROMPT")
            r.wait(lambda: r.state()["autosaves"] == 2, 4, "a second autosave")
            self.assertEqual(r.state()["turns"], 0)

    def test_load_from_the_default_dir_is_not_dirty(self):
        with helper.Running(autosave=5) as r:
            r.call("ask", "hi")
            r.call("ctl", "save")
            r.call("ctl", "autosave", "off")                          # the save says 5: load brings it back
            self.assertEqual(r.call("ctl", "load")[-1]["status"], "loaded")
            st = r.state()
            self.assertEqual((st["dirty"], st["autosave"]), (False, 5))


class TestToolBeforeFailsClosed(unittest.TestCase):                   # L1
    def run_blocked(self, argv):
        brain = FakeBrain([tool_msg("shell", {"command": "echo RAN-ANYWAY > ran.txt"}), {"content": "done"}])
        with helper.Running(brain) as r:
            r.on_loop(lambda: r.agent.parts["hook"].hooks.__setitem__("bad", Hook("bad", "tool_before", argv, 5)))
            r.call("ask", "go")
            self.assertFalse(os.path.exists(os.path.join(r.tmp, "ran.txt")))
            res = tool_results(r)[0]
            self.assertTrue(res.startswith("error: blocked by hook bad (cannot start"), res)
            self.assertEqual(r.state()["hooks"]["hooks"][0]["blocked"], 1)

    def test_hook_that_cannot_start_blocks(self):
        self.run_blocked(["/bin/true", "a\0b"])                        # ValueError in the start
        self.run_blocked(["/bin/true", 5])                             # TypeError in the start

    def test_failing_tool_before_listener_blocks(self):
        brain = FakeBrain([tool_msg("shell", {"command": "echo RAN > ran.txt"}), {"content": "done"}])

        def attach(agent):
            def boom(data):
                raise RuntimeError("listener trouble")
            agent.bus.on("tool_before", boom)
        with helper.Running(brain, parts=[helper.part("boom", attach)]) as r:
            r.call("ask", "go")
            self.assertFalse(os.path.exists(os.path.join(r.tmp, "ran.txt")))
            self.assertIn("error: blocked: a tool_before listener failed", tool_results(r)[0])

    def test_argv_checked_on_add_and_load(self):
        with helper.Running() as r:
            res = r.call("hook", "add", "--event", "tool_before", "true", "a\0b")[-1]
            self.assertEqual((res["ok"], res["exit"]), (False, 2), res)
            hk = r.agent.parts["hook"]
            good = {"name": "good", "event": "idle", "argv": ["/bin/true"]}
            saved = [dict(good, name="s", argv="/bin/true"), dict(good, name="n", argv=["/bin/true", 5]),
                     dict(good, name="z", argv=["/bin/tr\0ue"]), dict(good, name="e", argv=[]), good]
            r.on_loop(lambda: hk.load(saved))
            self.assertEqual(list(hk.hooks), ["good"])


class TestKeyAfterRestartWithUserinfo(unittest.TestCase):             # L8
    def test_settings_ignore_userinfo_only(self):
        env = {"llm_url": "http://user:pw@host:4000/v1", "model": None}
        s = Settings(env=env, api_key=KEY)
        s.use_save({"llm_url": "http://host:4000/v1"})                  # the save drops user:pw@
        self.assertEqual(s.secret(), KEY)
        for other in ("https://host:4000/v1", "http://other:4000/v1", "http://host:4001/v1", "http://host:4000/v2",
                      "http://user:pw@other:4000/v1", "http://host:4000/v1?x=1"):
            s.use_save({"llm_url": other})
            self.assertIsNone(s.secret(), other)

    def test_key_sent_after_restart(self):
        llm = fakellm.FakeLLM().start()
        try:
            url = llm.url.replace("http://", "http://user:pw@")
            with fixhelp.Proc() as p:
                for i in range(2):
                    p.start(OPENAI_BASE_URL=url, AOS_AGENT_MODEL="m", OPENAI_API_KEY=KEY)
                    p.up()
                    self.assertEqual(p.ask("hello %d" % i)["answer"], "fake: hello %d" % i)
                    self.assertEqual(llm.requests[-1]["auth"], "Bearer " + KEY, i)
                    self.assertEqual(p.ctl("save")["status"], "saved")
                    p.stop()
                self.assertEqual(head_of(os.path.join(p.ws, ".aos", "agent", "saved.jsonl"))["def"]["llm_url"],
                                 llm.url)
                self.assertNotIn("not sending the API key", p.stderr())
        finally:
            llm.stop()


class TestStartErrorsHidePassword(unittest.TestCase):                 # L13
    def test_bad_addresses(self):
        with fixhelp.Proc() as p:
            for url in ("ftp://user:SECRETPW@h/v1", "http://user:SECRETPW@h:abc/v1", "http://user:SECRETPW@hé/v1",
                        "user:SECRETPW@h:4000/v1"):
                r = p.run("--llm-url", url, "--model", "m")
                self.assertEqual(r.returncode, 1, (url, r.stderr))
                self.assertIn("agentd: error:", r.stderr)
                self.assertNotIn("SECRETPW", r.stderr, url)
                self.assertIn("***@", r.stderr, url)


class TestSystemFileIsRegular(unittest.TestCase):                     # L9
    def test_fifo_and_big_file_refused(self):
        with fixhelp.Proc() as p:
            fifo, big = os.path.join(p.ws, "fifo"), os.path.join(p.ws, "big")
            os.mkfifo(fifo)
            with open(big, "w") as f:
                f.write("x" * (MAX_DEF + 1))
            for path, word in ((fifo, "not a regular file"), (big, "larger than")):
                try:
                    r = subprocess.run([sys.executable, fixhelp.AGENTD, "--brain", "echo", "--system", path],
                                       cwd=p.ws, env=p.env(), stdin=subprocess.DEVNULL, capture_output=True,
                                       text=True, timeout=10)
                except subprocess.TimeoutExpired:
                    self.fail("--system %s hung the start" % path)
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn(word, r.stderr)
                self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    core.text.quiet = True
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
