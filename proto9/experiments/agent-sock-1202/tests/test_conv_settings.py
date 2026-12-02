#!/usr/bin/env python3
"""agent.conv (turns, messages, replace, size), agent.settings (get, set, unset, reset, layers; the key can be
set but never read back; the brain is made again), and what parts save with the conversation ("parts")."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import helper  # noqa: E402
import core.text  # noqa: E402
from core.agent import Agent  # noqa: E402
from core.brain_fake import FakeBrain  # noqa: E402
from core.settings import DEFAULT_SYSTEM  # noqa: E402


def head(r):
    with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
        return json.loads(f.readline())


class TestConv(unittest.TestCase):
    def test_turns_messages_size_and_replace(self):
        seen = []

        def attach(agent):
            agent.bus.on("conv_changed", seen.append)
        with helper.Running(parts=[helper.part("watch", attach)]) as r:
            for t in ("one", "two", "three"):
                r.call("ask", t)
            conv = r.agent.conv
            self.assertEqual([(t["turn"], len(t["records"])) for t in conv.turns()], [(1, 2), (2, 2), (3, 2)])
            msgs = conv.messages("SYS")
            self.assertEqual((msgs[0], len(msgs), msgs[1]["content"]), ({"role": "system", "content": "SYS"},
                                                                       7, "one"))
            self.assertEqual(len(conv.messages()), 6)
            size = conv.size()
            self.assertEqual((size["turns"], size["messages"]), (3, 6))
            self.assertEqual(size["bytes"], sum(len(json.dumps(x, ensure_ascii=False)) + 1 for x in conv.records))
            r.call("ctl", "save")
            self.assertFalse(r.state()["dirty"])

            async def squash():                          # as a compact part would: between turns
                conv.replace(0, 4, [{"role": "assistant", "content": "summary of turns 1-2"}], who="test")
            r.on_loop(lambda: r.agent.loop.exclusive(squash, "compacting"))
            r.wait(lambda: seen, what="conv_changed")
            self.assertEqual(seen, [{"who": "test"}])
            st = r.state()
            self.assertEqual((st["turns"], st["messages"], st["dirty"]), (2, 3, True))
            self.assertEqual([x["msg"]["content"] for x in r.agent.conv.records],
                             ["summary of turns 1-2", "three", "echo: three"])
            self.assertEqual(r.call("ask", "after")[-1]["answer"], "echo: after")
            self.assertRaises(ValueError, conv.replace, 0, 0, [{"turn": "x", "msg": {}}], "test")


class TestSettings(unittest.TestCase):
    def test_get_set_unset_reset_layers(self):
        made = []

        def make(settings):
            made.append((settings.get("model"), settings.secret()))
            return FakeBrain()
        with helper.Running(None, model="opt-model", llm_url="http://x/v1", make_brain=make, api_key="k-1") as r:
            r.agent.brain = None
            r.agent._configure(None)                     # (the helper gave a brain; make one the agentd way)
            s = r.agent.settings
            self.assertEqual(made[-1], ("opt-model", "k-1"))
            self.assertEqual((s.get("model"), s.get("system"), s.get("name")), ("opt-model", DEFAULT_SYSTEM, "agent"))
            lay = s.layers()
            self.assertEqual((lay["model"]["from"], lay["model"]["layers"]), ("option", {"option": "opt-model"}))
            self.assertNotIn("api_key", json.dumps(lay))
            self.assertRaises(KeyError, s.get, "api_key")
            r.on_loop(lambda: s.set("model", "new-model"))
            self.assertEqual((s.get("model"), s.came("model"), made[-1]), ("new-model", "runtime", ("new-model", "k-1")))
            r.on_loop(lambda: s.set("api_key", "k-2"))
            self.assertEqual(made[-1], ("new-model", "k-2"))
            r.on_loop(lambda: s.set("autosave", 30))
            self.assertEqual(r.state()["autosave"], 30)
            self.assertIsNotNone(r.agent.parts["ctl_save"].handle)       # model changed: unsaved, timer (r10 M3)
            for bad in (("model", ""), ("autosave", 0.5), ("nonsense", "x"), ("name", 3)):
                self.assertRaises(ValueError, s.set, *bad)
            self.assertEqual(s.get("model"), "new-model")
            r.call("ctl", "save")
            h = head(r)
            self.assertEqual((h["def"]["model"], h["def"]["autosave"]), ("new-model", 30))
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                self.assertNotIn("k-2", f.read())
            self.assertNotIn("k-2", json.dumps(r.state()))
            r.on_loop(lambda: s.unset("model"))
            self.assertEqual((s.get("model"), made[-1][0]), ("opt-model", "opt-model"))
            r.on_loop(s.reset)
            self.assertEqual((s.get("autosave"), s.secret(), made[-1]), (None, "k-1", ("opt-model", "k-1")))
            self.assertEqual(r.state()["autosave"], None)

    def test_a_brain_that_cannot_be_made_undoes_the_change(self):
        def make(settings):
            if settings.get("llm_url") == "bad":
                raise __import__("core.errors").errors.SetupError("the model address must look like http://")
            return FakeBrain()
        with helper.Running(None, model="m", llm_url="http://x", make_brain=make) as r:
            r.agent.brain = None
            r.agent._configure(None)
            s = r.agent.settings
            with self.assertRaises(ValueError) as cm:
                r.on_loop(lambda: s.set("llm_url", "bad"))
            self.assertIn("must look like", str(cm.exception))
            self.assertEqual(s.get("llm_url"), "http://x")


class TestSavedParts(unittest.TestCase):
    def test_parts_in_the_save_and_unknown_ones(self):
        box = {"note": "hello"}

        def attach(agent):
            agent.reg.saved("note", lambda: dict(box), lambda v: box.update(note=(v or {}).get("note")))
        lines = []
        with helper.Running(parts=[helper.part("note", attach)]) as r:
            r.call("ask", "x")
            r.call("ctl", "save")
            h = head(r)
            self.assertEqual(h["parts"], {"note": {"note": "hello"}})
            box["note"] = "changed"
            r.call("ctl", "load")
            self.assertEqual(box["note"], "hello")
            other = os.path.join(r.tmp, "other")
            r.call("ctl", "save", other)
            path = os.path.join(other, "saved.jsonl")
            with open(path) as f:
                rows = f.read().splitlines()
            first = json.loads(rows[0])
            first["parts"]["ghost"] = {"x": 1}
            os.chmod(path, 0o600)
            with open(path, "w") as f:
                f.write("\n".join([json.dumps(first)] + rows[1:]) + "\n")
            out = r.call("ctl", "load", other)
            self.assertIn("skipped saved state of parts that are not here: ghost", out[-1]["text"])
            self.assertIn("skipped saved state", out[0]["out"])
            tmp = r.tmp
            core.text.sink = lines.append
            try:
                agent = Agent(os.path.join(tmp, "bob2"), FakeBrain(), cwd=tmp, load=other, agent_dir=".aos/agents/two")
                agent.setup()
                agent.abandon()
            finally:
                core.text.sink = None
            self.assertIn("skipped saved state of parts that are not here: ghost, note", lines)


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
