#!/usr/bin/env python3
"""agent.loop (core/loop.py): enqueue, job, busy, result, exclusive, the gate (ctl pause / resume, also on
ctl.in; cancel and stop still work while paused), usage."""
import json
import os
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402


def tool_msg(cmd):
    return {"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
        "name": "shell", "arguments": json.dumps({"command": cmd})}}]}


class Probe:
    """A part: 'loopy enqueue TEXT' / 'loopy job ID' / 'loopy result ID' / 'loopy busy' / 'loopy excl'."""

    def __init__(self):
        self.seen = []

    def attach(self, agent):
        agent.reg.command("loopy", self.run)
        return self

    async def run(self, agent, call):
        lp, what = agent.loop, call.args[0]
        if what == "enqueue":
            job, pos = lp.enqueue(call.args[1], "loopy")
            call.out("%d %d\n" % (job.id, pos))
        elif what == "job":
            j = lp.job(int(call.args[1]))
            call.out("%s\n" % (j.text if j else None))
        elif what == "result":
            call.out(json.dumps(lp.result(int(call.args[1]))) + "\n")
        elif what == "busy":
            call.out("%s\n" % lp.busy())
        elif what == "excl":
            async def work():
                self.seen.append((lp.current, lp.stage, lp.busy(), lp.turn_task))
                return "worked"
            call.out(await lp.exclusive(work, "compacting") + "\n")
        return 0


class TestLoop(unittest.TestCase):
    def test_enqueue_job_busy_result_exclusive(self):
        p = Probe()
        brain = FakeBrain(delay=0.6)
        with helper.Running(brain, parts=[helper.part("loopy", p.attach)]) as r:
            self.assertEqual(r.tool("loopy", "busy").stdout, "False\n")
            self.assertEqual(r.tool("loopy", "enqueue", "first").stdout, "1 0\n")
            self.assertEqual(r.tool("loopy", "enqueue", "second").stdout, "2 1\n")
            self.assertEqual(r.tool("loopy", "job", "2").stdout, "second\n")
            self.assertEqual(r.tool("loopy", "busy").stdout, "True\n")
            excl = r.tool("loopy", "excl", timeout=20)                     # waits behind both turns
            self.assertEqual(excl.stdout, "worked\n")
            self.assertEqual(p.seen, [(None, "compacting", True, None)])
            self.assertEqual(r.state()["turns"], 2)
            self.assertEqual(r.tool("loopy", "job", "2").stdout, "None\n")
            res = json.loads(r.tool("loopy", "result", "1").stdout)
            self.assertEqual((res["status"], res["answer"]), ("done", "echo: first"))
            self.assertEqual(r.tool("loopy", "result", "99").stdout, "null\n")
            brain.delay = 0
            r.call("ctl", "save")
            r.call("ask", "third")
            r.call("ctl", "load")                                          # results of earlier runs: from conv
            r.agent.loop.results.clear()
            self.assertEqual(r.tool("loopy", "result", "3").stdout, "null\n")      # not in the save: unknown
            res = json.loads(r.tool("loopy", "result", "2").stdout)
            self.assertEqual((res["status"], res["answer"]), ("ended", "echo: second"))

    def test_pause_between_steps_and_resume(self):
        brain = FakeBrain([tool_msg("echo ran"), {"content": "first done"}], delay=0.8)
        with helper.Running(brain) as r:
            r.call("say", "one")
            r.wait(lambda: r.state()["stage"] == "thinking", what="thinking")
            out = r.call("ctl", "pause")
            self.assertEqual((out[-1]["status"], out[-1]["paused"], out[-1]["exit"]), ("paused", True, 0))
            self.assertEqual(r.call("ctl", "pause")[-1]["text"], "already paused")
            r.wait(lambda: r.state()["stage"] == "paused", 3, "the gate")
            st = r.state()
            self.assertEqual((st["paused"], st["current"], len(brain.calls), r.agent.parts["shell"].spawned),
                             (True, 1, 1, 0))                             # the model call ended, the tool waits
            r.call("say", "two")
            time.sleep(0.3)
            self.assertEqual((r.state()["queue"], r.state()["stage"]), (1, "paused"))
            self.assertEqual(r.tool("ctl", "resume").stdout, "resumed\n")
            r.wait(lambda: r.state()["turns"] == 2, 10, "both turns")
            self.assertEqual(r.agent.parts["shell"].spawned, 1)
            self.assertFalse(r.state()["paused"])
            self.assertEqual(r.tool("ctl", "resume").stdout, "not paused\n")

    def test_pause_on_ctl_in_waits_before_the_next_turn(self):
        with helper.Running(FakeBrain()) as r:
            with open(os.path.join(r.agent.dir, "ctl.in"), "w") as f:
                f.write("pause\n")
            r.wait(lambda: r.state()["paused"], what="paused via ctl.in")
            r.call("say", "held")
            time.sleep(0.3)
            st = r.state()
            self.assertEqual((st["queue"], st["turns"], st["stage"]), (1, 0, "idle"))   # queued, not started
            self.assertEqual(r.call("ctl", "load")[-1]["status"], "busy")
            with open(os.path.join(r.agent.dir, "ctl.in"), "w") as f:
                f.write("resume\n")
            r.wait(lambda: r.state()["turns"] == 1, what="the held turn")

    def test_cancel_and_stop_while_paused(self):
        brain = FakeBrain([tool_msg("echo a"), tool_msg("echo b")], delay=0.5)
        r = helper.Running(brain)
        with r:
            r.call("say", "one")
            r.wait(lambda: r.state()["stage"] == "thinking", what="thinking")
            r.call("ctl", "pause")
            r.wait(lambda: r.state()["stage"] == "paused", 3, "the gate")
            out = r.call("ctl", "cancel")[-1]
            self.assertEqual((out["status"], out["cancelled"]), ("cancelled", 1))
            self.assertTrue(r.state()["paused"])                          # still paused for the next ones
            r.call("say", "two")
            t0 = time.monotonic()
            out = r.call("ctl", "stop")[-1]
            self.assertEqual((out["status"], out["dropped"]), ("stopped", [2]))
            self.assertLess(time.monotonic() - t0, 3)

    def test_usage(self):
        brain = FakeBrain([{"content": "a", "usage": {"prompt_tokens": 3, "total_tokens": 5}}, {"content": "b"}])
        with helper.Running(brain) as r:
            self.assertIsNone(r.agent.loop.usage)
            r.call("ask", "x")
            self.assertEqual(r.agent.loop.usage, {"prompt_tokens": 3, "total_tokens": 5})
            r.call("ask", "y")
            self.assertIsNone(r.agent.loop.usage)                          # the last reply had none

    def test_http_brain_keeps_usage(self):
        import asyncio
        import fakellm
        from core.brain_http import HttpBrain
        llm = fakellm.FakeLLM().start()
        try:
            b = HttpBrain(llm.url, "m")
            asyncio.run(b([{"role": "user", "content": "x"}], None))
            self.assertEqual(b.usage, {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2})
        finally:
            llm.stop()


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
