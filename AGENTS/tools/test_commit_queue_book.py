#!/usr/bin/env python3
# Tests for commit_queue.py progress ops (set, append, delete, upsert alias, move) and the old-format auto-migration.
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.realpath(__file__))
CQ = os.path.join(HERE, "commit_queue.py")
sys.path.insert(0, HERE)
from commit_queue_base import DAY_TEMPLATE  # noqa: E402

E = lambda **k: dict({"title": "t", "flow": "", "what": ["w"], "next": "", "see": [], "since": "12-01"}, **k)
CATS = {"doing-a": {"a1": E(), "a2": E(next="n", see=["[x](x.md)"])}, "user-b": {"b1": E(title="u")}, "paused": {"p1": E(what="s")}}


def dumps(d):
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


def old_files():
    f = {"AGENTS/progress.json": dumps({"_description": ["old"], "_fields": {"x": "y"},
                                    "categories": {n: {"$ref": f"progress/{n}.json"} for n in CATS}})}
    for n, o in CATS.items():
        f[f"AGENTS/progress/{n}.json"] = dumps({"_title": n + "-zh", "open": o})
    f["thinking/2026-12/README.md"] = "# m\n\n| 日 | 份 | 摘要 |\n|---|---|---|\n| [2026-12-19](19/README.md) | 1 | x |\n"
    f["thinking/2026-12/20/README.md"] = DAY_TEMPLATE.format(date="2026-12-20", month="2026-12") + "| [old](old.md) | old thing |\n"
    return f


def run(*a, cwd=None):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.repo, self.cache = self.d + "/r", self.d + "/c"
        os.makedirs(self.repo)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@t")
        self.git("config", "user.name", "t")
        self.put(old_files())
        self.git("add", "-A")
        self.git("commit", "-qm", "init")
        self.n = 0
        self.addCleanup(shutil.rmtree, self.d)

    def git(self, *a):
        p = run("git", *a, cwd=self.repo)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def put(self, files):
        for p, t in files.items():
            os.makedirs(os.path.dirname(os.path.join(self.repo, p)), exist_ok=True)
            with open(os.path.join(self.repo, p), "w", encoding="utf-8") as f:
                f.write(t)

    def head(self, p):
        return self.git("show", "HEAD:" + p)

    def hj(self, p):
        return json.loads(self.head(p))

    def sub(self, ops=(), files=(), msg="m"):
        self.n += 1
        mf = f"{self.d}/m{self.n}"
        with open(mf, "w") as f:
            f.write(msg)
        cmd = [sys.executable, CQ, "submit", "--repo", self.repo, "--cache", self.cache, "--line", "t", "--msg-file", mf, "--wait", "5"]
        for o in ops:
            cmd += ["--op", json.dumps(o)]
        if files:
            cmd += ["--files", *files]
        p = run(*cmd)
        return json.loads(p.stdout.strip().splitlines()[-1]), p.returncode

    def mig(self):
        r, c = self.sub([{"op": "progress_delete", "key": "nokey"}])
        self.assertEqual(c, 0, r)
        return r

    def ok(self, ops, **kw):
        r, c = self.sub(ops, **kw)
        self.assertEqual(c, 0, r)
        return r

    def code(self, ops, **kw):
        r, c = self.sub(ops, **kw)
        return c, r.get("code"), r.get("error", "")


class T(Base):
    def test_migration(self):
        r = self.mig()
        self.assertTrue(any("no key" in w for w in r["warnings"]))
        hub = self.hj("AGENTS/progress.json")
        self.assertEqual(list(hub), ["_description", "categories", "freeze"])
        self.assertEqual((list(hub["categories"]), list(hub["freeze"])), (["doing-a", "user-b"], ["paused"]))
        self.assertEqual(len(hub["_description"]), 4)
        for n, o in CATS.items():
            new = self.hj(f"AGENTS/progress/{n}.json")
            self.assertEqual(new["_title"], n + "-zh")
            for k, v in o.items():
                self.assertEqual(new[k], {f: x for f, x in v.items() if x not in ("", [])})
        with open(self.repo + "/AGENTS/progress.json") as f:
            self.assertIn("freeze", f.read())      # working tree followed
        self.assertEqual(self.sub([{"op": "progress_delete", "key": "nokey"}])[0]["code"], "NothingToCommit")   # idempotent

    def test_set_append_delete(self):
        self.mig()
        P = lambda: self.hj("AGENTS/progress/doing-a.json")
        self.ok([{"op": "progress_set", "key": "a1", "value": "just text"}])
        self.assertEqual(P()["a1"], "just text")
        self.ok([{"op": "progress_set", "key": "a2", "field": "next", "value": None}])
        self.assertEqual((P()["a2"]["next"], P()["a2"]["title"]), (None, "t"))
        self.ok([{"op": "progress_set", "key": "n1", "field": "x", "value": 1, "category": "doing-a"}])
        self.assertEqual(P()["n1"], {"x": 1})
        c, code, err = self.code([{"op": "progress_set", "key": "a1", "field": "x", "value": 1}])
        self.assertEqual((c, code), (2, "OpFailed"))
        self.assertIn("not a JSON object", err)
        self.ok([{"op": "progress_append", "key": "n2", "value": "v", "category": "doing-a"}])
        self.ok([{"op": "progress_append", "key": "n2", "value": {"k": 1}}])
        self.assertEqual(P()["n2"], ["v", {"k": 1}])
        self.ok([{"op": "progress_append", "key": "a1", "value": "more"}])
        self.assertEqual(P()["a1"], ["just text", "more"])
        self.ok([{"op": "progress_append", "key": "a2", "field": "see", "value": "z"}, {"op": "progress_append", "key": "a2", "field": "log", "value": 2}])
        self.assertEqual((P()["a2"]["see"], P()["a2"]["log"]), (["[x](x.md)", "z"], [2]))
        self.ok([{"op": "progress_delete", "key": "a2", "field": "see"}])
        self.assertNotIn("see", P()["a2"])
        r = self.ok([{"op": "progress_delete", "key": "a2", "field": "nope"}, {"op": "progress_delete", "key": "n2"}])
        self.assertIn("no field", " ".join(r["warnings"]))
        self.assertNotIn("n2", P())

    def test_upsert_alias_and_category_errors(self):
        self.mig()
        r = self.ok([{"op": "progress_upsert", "key": "a1", "entry": {"anything": [1]}}])
        self.assertIn("progress_upsert: use progress_set (whole entry) or progress_set with field", r["warnings"])
        self.assertEqual(self.hj("AGENTS/progress/doing-a.json")["a1"], {"anything": [1]})
        c, code, err = self.code([{"op": "progress_set", "key": "zz", "value": 1}])
        self.assertEqual((c, code), (3, "OpBad"))
        self.assertIn("categories: doing-a, user-b; freeze: paused", err)
        self.assertEqual(self.code([{"op": "progress_set", "key": "zz", "value": 1, "category": "nope"}])[0], 3)

    def test_move(self):
        self.mig()
        self.ok([{"op": "progress_set", "key": "a1", "value": "moved", "category": "paused"}])
        self.assertNotIn("a1", self.hj("AGENTS/progress/doing-a.json"))
        self.assertEqual(self.hj("AGENTS/progress/paused.json")["a1"], "moved")
        self.assertEqual(self.code([{"op": "progress_set", "key": "a1", "field": "f", "value": 1, "category": "user-b"}])[0], 3)


if __name__ == "__main__":
    unittest.main()
