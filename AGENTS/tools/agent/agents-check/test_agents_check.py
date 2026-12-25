#!/usr/bin/env python3
"""agents-check 的測試：在暫存夾搭一個最小的 AGENTS/，先確認會過，再逐一弄壞，確認每種都抓得到。
用法：python3 AGENTS/tools/agent/agents-check/test_agents_check.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.realpath(__file__))
SKILL = "---\nname: %s\ndescription: d\nwalked: 2026-12-25 x\n---\n\n# s\n"
MEMORY = "---\nname: m\ndescription: d\ntype: user\n---\n\nm\n"
LEAF = "# x\n\n一句【讀碼】\n"
with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
    CONFIG = json.load(f)
CONFIG["known_over"] = {"tools/big.py": "why"}      # 其餘就是本專案的設定
ITEM = {"description": "d", "keywords": ["k"], "basis": "aos@1a339fd02", "verified": "2026-12-25", "evidence": ["code"]}
TOOL = {"description": "d", "writes": "none"}


class AgentsCheck(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        shutil.copytree(HERE, self.path("AGENTS/tools/agent/agents-check"), ignore=shutil.ignore_patterns("__pycache__"))
        self.write("AGENTS/tools/agent/agents-check/config.json", json.dumps(CONFIG, ensure_ascii=False))
        tops = ["index.md", "handoff.md", "skills/index.md", "memory/index.md", "notes.md", "library/_index.json", "tools/_index.json"]
        self.write("AGENTS/index.md", "".join("- [x](%s)\n" % t for t in tops) + "- [x](skills/)\n- [x](memory/)\n- [x](notes/)\n- [x](library/)\n- [x](tools/)\n")
        self.write("AGENTS.md", "[a](AGENTS/index.md)\n")
        self.write("AGENTS/handoff.md", "# h\n")
        self.write("AGENTS/notes.md", "[a](notes/aos/usage.md)\n")
        self.write("AGENTS/tools/cmd", "#!/bin/sh\n")
        self.write("AGENTS/tools/cmd_part.py", "x = '/home/someone'\n")
        self.write("AGENTS/notes/aos/usage.md", "# 用法\n\n<a id=here></a>\n")
        for top, main, name, text in (("skills", "SKILL.md", "s", SKILL % "s"), ("memory", "memory.md", "m", MEMORY)):
            self.write("AGENTS/%s/index.md" % top, "# i\n\n[d](index-detail.md) [c](index-code.md)\n\n- [%s](%s/%s)：d\n" % (name, name, main))
            self.write("AGENTS/%s/index-detail.md" % top, "## %s\n" % name)
            self.write("AGENTS/%s/index-code.md" % top, "# c\n")
            self.write("AGENTS/%s/%s/%s" % (top, name, main), text)
        self.table("library", {"engine": {"description": "d", "index": "engine/_index.json"}})
        self.table("library/engine", {"x.md": ITEM})
        self.write("AGENTS/library/engine/x.md", LEAF)
        self.table("tools", {"agent": {"description": "d", "index": "agent/_index.json"}, "cmd": dict(TOOL, parts=["cmd_*"])})
        self.table("tools/agent", {"agents-check": TOOL})

    def path(self, name):
        return os.path.join(self.root, name)

    def write(self, name, text):
        os.makedirs(os.path.dirname(self.path(name)), exist_ok=True)
        with open(self.path(name), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name):
        if os.path.exists(self.path(name)):
            with open(self.path(name), encoding="utf-8") as f:
                return f.read()

    def table(self, folder, value):
        self.write("AGENTS/%s/_index.json" % folder, json.dumps(value, ensure_ascii=False))

    def run_check(self):
        r = subprocess.run([sys.executable, self.path("AGENTS/tools/agent/agents-check/.exec")], capture_output=True, text=True)
        self.assertEqual(r.stderr, "")
        return r.returncode, r.stdout

    def test_minimal_tree_passes(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_allowed_things_and_exempt_folders(self):
        self.write("AGENTS/handoff.md", "/tmp/x aos req x a.py:12 /mnt/c/Users/someone noreply@anthropic.com\n[a](notes/aos/usage.md#here) [b](notes/aos/usage.md#用法)\n")
        self.write("AGENTS/inbox/done/old.md", "/home/someone [a](gone.md)\n" + "x" * 9000)
        self.write("AGENTS/source/a/system.md", "/home/someone\n" + "x\n" * 500)
        self.write("AGENTS/progress/a.json", "[]")
        self.write("AGENTS/tools/big.py", "#" * 300 + "\n")
        self.table("tools", {"agent": {"description": "d", "index": "agent/_index.json"}, "cmd": dict(TOOL, parts=["cmd_*", "big.py"])})
        self.write("AGENTS/index.md", self.read("AGENTS/index.md") + "- [x](inbox/)\n- [x](source/)\n- [x](progress/)\n")
        code, out = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertTrue(out.startswith("OK："), out)
        self.assertIn("已知：why", out)

    def test_unmarked_leaf_is_unrated(self):
        self.write("AGENTS/library/engine/x.md", "# x\n")
        self.assertIn("evidence", self.run_check()[1])
        self.table("library/engine", {"x.md": dict(ITEM, evidence=["unrated"])})
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_each_breakage_is_reported(self):
        cases = [
            ("AGENTS/handoff.md", "x\n" * 300 + "x", "超標"),
            ("AGENTS/handoff.md", "字" * 2731, "超標"),
            ("AGENTS/tools/cmd_part.py", "x\n" * 901, "超標"),
            ("AGENTS/tools/cmd_part.py", "#" * 201, "超過 200 字元"),
            ("AGENTS/progress/a.json", "{", "JSON 讀不了"),
            ("AGENTS/progress/a.json", '"%s"' % ("x" * 24600), "超標"),
            ("AGENTS/handoff.md", '[a](nope.md "t")\n', "連結壞了"),
            ("AGENTS/handoff.md", "[a][r]\n\n[r]: nope.md\n", "連結壞了"),
            ("AGENTS/handoff.md", "[a](notes/aos/usage.md#no)\n", "沒有這個標題"),
            ("AGENTS/handoff.md", "sk-ant-" + "a" * 20, "token"),
            ("AGENTS/handoff.md", "/home/someone/x\n", "家目錄"),
            ("AGENTS/handoff.md", "a@example.com\n", "電子郵件"),
            ("AGENTS/extra.md", "x\n", "漏了 extra.md"),
            ("AGENTS/notes/lost.md", "x\n", "走不到"),
            ("AGENTS/tools/stray.py", "x\n", "漏了 stray.py"),
            ("AGENTS/tools/_index.json", json.dumps({"cmd": dict(TOOL, parts=["cmd_*", "zz*"])}), "沒有對到任何檔案"),
            ("AGENTS/skills/s/SKILL.md", (SKILL % "s").replace("walked: 2026-12-25 x\n", ""), "缺 walked"),
            ("AGENTS/library/engine/x.md", "一句【實機】\n", "evidence"),
            ("AGENTS/library/engine/x.md", LEAF + "\n二句【試過】\n", "不認得的標記"),
            ("AGENTS/library/engine/_index.json", json.dumps({"x.md": dict(ITEM, verified="")}), "缺 verified"),
            ("AGENTS/library/engine/_index.json", json.dumps({"x.md": dict(ITEM, keywords="k")}), "陣列"),
            ("AGENTS/library/engine/_index.json", json.dumps({"x.md": {k: v for k, v in ITEM.items() if k != "basis"}}), "缺 basis"),
            ("AGENTS/library/_index.json", json.dumps({"engine": {"description": "d", "index": "e/_index.json"}}), "index 要是"),
        ]
        for name, text, expected in cases:
            old = self.read(name)
            self.write(name, text)
            with self.subTest(expected=expected, name=name):
                code, out = self.run_check()
                self.assertEqual(code, 1)
                self.assertIn(expected, out)
            os.remove(self.path(name)) if old is None else self.write(name, old)
        os.makedirs(self.path("AGENTS/notes/empty"))
        self.assertIn("空資料夾", self.run_check()[1])


if __name__ == "__main__":
    unittest.main()
