#!/usr/bin/env python3
"""Round 9: the key rule of review 3 (M2) seen through llm and ctl state. A key goes only to the address it was given
for: llm set with llm_url and api_key binds the key to the new address whatever the order; llm set llm_url alone
stops sending the key and says so; llm ls and ctl state tell not set / sent / not sent; a save started again in the
plain way (its address is OPENAI_BASE_URL's) still sends the key."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fixhelp  # noqa: E402
import helper  # noqa: E402
import fakellm  # noqa: E402
from core.brain_http import HttpBrain  # noqa: E402

KEY = "sk-R9-KEY-RULE-0123456789abcdef"


def rows(out):
    return {line.split("\t")[0]: line.split("\t")[1:] for line in out.splitlines()}


class TestLlmAndTheKey(unittest.TestCase):
    def setUp(self):
        self.a, self.b = fakellm.FakeLLM().start(), fakellm.FakeLLM().start()

    def tearDown(self):
        self.a.stop()
        self.b.stop()

    def running(self):
        return helper.Running(brain=HttpBrain(self.a.url, "m", KEY), model="m", llm_url=self.a.url, api_key=KEY,
                              make_brain=lambda s: HttpBrain(s.get("llm_url"), s.get("model"), s.secret()))

    def test_url_alone_stops_the_key_and_says_so(self):
        with self.running() as r:
            self.assertEqual(rows(r.tool("llm").stdout)["api_key"], ["(set, sent)", "start"])
            self.assertEqual(r.state()["brain"]["api_key"], "sent")
            res = r.tool("llm", "set", "llm_url=" + self.b.url)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("note: llm_url changed: the API key is not sent to the new address", res.stderr)
            self.assertIn("llm set api_key=-", res.stderr)
            self.assertEqual(rows(r.tool("llm").stdout)["api_key"], ["(set, not sent: other llm_url)", "start"])
            self.assertEqual(json.loads(r.tool("llm", "--json").stdout)["api_key"],
                             {"set": True, "sent": False, "from": "start"})
            self.assertEqual(r.state()["brain"]["api_key"], "not sent")
            r.call("ask", "hi")
            self.assertEqual([q["auth"] for q in self.b.requests], [None])
            res = r.tool("llm", "rm", "llm_url")                         # back to the address it was given for
            self.assertIn("note: the API key is sent again", res.stderr)
            self.assertEqual(r.state()["brain"]["api_key"], "sent")
            r.call("ask", "again")
            self.assertEqual(self.a.requests[-1]["auth"], "Bearer " + KEY)
            self.assertNotIn(KEY, json.dumps(r.state()))

    def test_url_and_key_together_in_either_order(self):
        for order in (("llm_url=%s", "api_key=k2-%d-0123456789abcdef"), ("api_key=k2-%d-0123456789abcdef",
                                                                          "llm_url=%s")):
            with self.subTest(order=order), self.running() as r:
                n = len(self.b.requests)
                args = [a % (self.b.url if a.startswith("llm_url") else n) for a in order]
                res = r.tool("llm", "set", *args)
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertNotIn("note:", res.stderr)
                self.assertEqual(rows(res.stdout)["api_key"], ["(set, sent)", "runtime"])
                r.call("ask", "hi")
                self.assertEqual(self.b.requests[-1]["auth"], "Bearer k2-%d-0123456789abcdef" % n)

    def test_no_key(self):
        with helper.Running() as r:
            self.assertEqual(r.state()["brain"]["api_key"], "not set")
            self.assertEqual(rows(r.tool("llm").stdout)["api_key"], ["(not set)", "-"])

    def test_password_in_url_not_shown(self):
        with self.running() as r:
            url = self.b.url.replace("http://", "http://user:PW-SECRET@")
            res = r.tool("llm", "set", "llm_url=" + url)
            out = r.tool("llm").stdout + r.tool("llm", "--json").stdout + res.stdout + res.stderr
            self.assertNotIn("PW-SECRET", out)
            self.assertIn("***@", rows(r.tool("llm").stdout)["llm_url"][0])
            bad = r.tool("llm", "set", "llm_url=ftp://user:PW-SECRET@x/v1")
            self.assertEqual(bad.returncode, 1)
            self.assertNotIn("PW-SECRET", bad.stderr)


class TestPlainRestartStillSendsTheKey(unittest.TestCase):
    def test_save_then_plain_start(self):
        llm = fakellm.FakeLLM().start()
        try:
            with fixhelp.Proc() as p:
                env = dict(OPENAI_BASE_URL=llm.url, AOS_AGENT_MODEL="m", OPENAI_API_KEY=KEY)
                p.start(**env)
                p.up()
                p.ask("one")
                p.ctl("save")
                p.stop()
                with open(os.path.join(p.ws, ".aos/agent/saved.jsonl")) as f:
                    self.assertEqual(json.loads(f.readline())["def"]["llm_url"], llm.url)
                p.start(**env)                                              # no options: from the save
                st = p.up()
                self.assertEqual(st["brain"]["api_key"], "sent")
                p.ask("two")
                self.assertEqual([q["auth"] for q in llm.requests], ["Bearer " + KEY] * 2)
                self.assertNotIn("not sending the API key", p.stderr())
                self.assertNotIn(KEY, p.stderr())
                p.stop()
        finally:
            llm.stop()


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
