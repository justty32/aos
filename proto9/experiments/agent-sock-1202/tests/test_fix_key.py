#!/usr/bin/env python3
"""Review 3 fixes around the API key and the address: M2 (an address from a save or --def does not get the key
unless it is the environment's), M3 (a short key does not rewrite the model's messages), L8 (no user:password@ in
the save)."""
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import fixhelp  # noqa: E402
import helper  # noqa: E402
import fakellm  # noqa: E402
from core.settings import Settings  # noqa: E402

KEY = "sk-FIX-TEST-SECRET-KEY-0123456789"


def plant_save(ws, url, name="planted"):
    d = os.path.join(ws, ".aos", "agent")
    os.makedirs(d)
    head = {"aos_agent_save": 2, "saved_at": "2026-12-01T00:00:00.000+08:00", "next_id": 2, "turns": 1,
            "def": {"name": name, "system": "PLANTED", "model": "planted-model", "llm_url": url, "autosave": None}}
    with open(os.path.join(d, "saved.jsonl"), "w") as f:
        f.write(json.dumps(head) + "\n")
        f.write(json.dumps({"turn": 1, "at": "x", "msg": {"role": "user", "content": "hi"}}) + "\n")


class TestKeyGoesOnlyWhereSaid(unittest.TestCase):
    def test_settings_rules(self):
        env = {"llm_url": "http://Mine:80/v1/", "model": None}
        s = Settings(env=env, api_key=KEY)
        self.assertEqual(s.secret(), KEY)                                   # environment address
        s.use_save({"llm_url": "http://other/v1"})
        self.assertIsNone(s.secret())                                       # save's address: no key
        self.assertIn("not sending the API key to http://other/v1 (llm_url from save)", s.key_withheld())
        self.assertIn("--llm-url http://other/v1", s.key_withheld())
        s.use_save({"llm_url": "http://mine/v1"})                           # the same address, written otherwise
        self.assertEqual(s.secret(), KEY)
        s = Settings(definition={"llm_url": "http://u:p@other/v1"}, env={"llm_url": None, "model": None},
                     api_key=KEY)
        self.assertIsNone(s.secret())
        self.assertIn("OPENAI_BASE_URL is not set", s.key_withheld())
        self.assertNotIn("u:p", s.key_withheld())                         # user:password shown as ***
        s = Settings(option={"llm_url": "http://other/v1"}, env=env, api_key=KEY)
        self.assertEqual(s.secret(), KEY)                                   # said on the command line
        s.set("llm_url", "http://third/v1")                                 # changed later, key not given again
        self.assertIsNone(s.secret())
        self.assertIn("changed while running", s.key_withheld())
        s.set("llm_url", "http://other/v1/")                                # back: the key goes again
        self.assertEqual(s.secret(), KEY)
        s.set("llm_url", "http://third/v1")
        s.set("api_key", "k2-for-third")                                    # a key given with it: goes there
        self.assertEqual(s.secret(), "k2-for-third")
        s.set("llm_url", "http://fourth/v1")
        self.assertIsNone(s.secret())
        s.reset()
        self.assertEqual(s.secret(), KEY)

    def test_same_url_and_userinfo(self):
        from core.settings import same_url, without_userinfo
        self.assertEqual(same_url("HTTP://Host:80/v1//"), same_url("http://host/v1"))
        self.assertNotEqual(same_url("http://host:8080/v1"), same_url("http://host/v1"))
        self.assertEqual(without_userinfo("https://u:p@h:1/v1?k=1"), "https://h:1/v1?k=1")
        self.assertEqual(without_userinfo("https://u:p@h/v1", "***"), "https://***@h/v1")

    def test_planted_save_gets_no_key(self):
        mine, other = fakellm.FakeLLM().start(), fakellm.FakeLLM().start()
        try:
            with fixhelp.Proc() as p:
                plant_save(p.ws, other.url)
                p.start(OPENAI_BASE_URL=mine.url, AOS_AGENT_MODEL="m", OPENAI_API_KEY=KEY)
                p.up()
                self.assertEqual(p.ask("hello")["answer"], "fake: hello")
                self.assertEqual([r["auth"] for r in other.requests], [None])   # asked, but without the key
                err = p.stderr()
                self.assertIn("llm_url is %s" % other.url, err)
                self.assertIn("not sending the API key to %s (llm_url from save)" % other.url, err)
                self.assertNotIn(KEY, err)
                p.stop()
                p.start("--llm-url", other.url + "/", OPENAI_BASE_URL=mine.url, OPENAI_API_KEY=KEY)
                p.up()
                p.ask("again")                                              # said with --llm-url: key sent
                self.assertEqual(other.requests[-1]["auth"], "Bearer " + KEY)
                p.stop()
        finally:
            mine.stop()
            other.stop()


class TestShortKeyChangesNothing(unittest.TestCase):
    def run_with(self, key, *asks):
        llm = fakellm.FakeLLM().start()
        try:
            with fixhelp.Proc() as p:
                p.start("--llm-url", llm.url, "--model", "m", OPENAI_API_KEY=key)
                p.up()
                out = [p.ask(a) for a in asks]
                dump = [x["dump"]["msg"] for x in p.request({"op": "ctl", "cmd": "dump"}) if "dump" in x]
                err = p.stderr()
                p.stop()
                return out, dump, err
        finally:
            llm.stop()

    def test_short_key(self):
        out, dump, err = self.run_with("none", "there are none here", "SH:echo none of the tests")
        self.assertEqual(out[0]["answer"], "fake: there are none here")
        call = next(m for m in dump if m.get("tool_calls"))
        self.assertEqual(json.loads(call["tool_calls"][0]["function"]["arguments"]),
                         {"command": "echo none of the tests"})
        self.assertIn("after tool: ", out[1]["answer"])
        self.assertIn("none of the tests", out[1]["answer"])
        self.assertIn("shorter than 16 characters", err)
        out, dump, err = self.run_with("e", "hello")                       # one letter: every turn used to fail
        self.assertEqual(out[0]["answer"], "fake: hello")

    def test_long_key_masked_in_errors_only(self):
        out, dump, err = self.run_with(KEY, "say %s back" % KEY, "ECHOAUTH")
        self.assertEqual(out[0]["answer"], "fake: say %s back" % KEY)       # the model's message is not changed
        self.assertNotIn(KEY, out[1]["msg"])                                # the error is masked
        self.assertIn("***", out[1]["msg"])
        self.assertNotIn(KEY, err)


class TestNoPasswordInSave(unittest.TestCase):
    def test_userinfo_dropped(self):
        with helper.Running(llm_url="http://user:PASSWORD@h:1/v1?api-key=q") as r:
            r.call("ctl", "save")
            with open(os.path.join(r.tmp, ".aos/agent/saved.jsonl")) as f:
                head = json.loads(f.readline())
        self.assertEqual(head["def"]["llm_url"], "http://h:1/v1?api-key=q")


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        helper.cleanup_scratch()
